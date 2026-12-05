"""Small deterministic, read-only sales analysis tools for the admin prototype.

The caller supplies a trusted database path in server code. Model output must
never be used as a SQL fragment or filesystem path.
"""
from datetime import date
import sqlite3
from pathlib import Path


def _day(value, name):
    if not isinstance(value, str):
        raise ValueError(f"{name} must be an ISO date")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an ISO date") from exc
    if parsed.isoformat() != value:
        raise ValueError(f"{name} must be YYYY-MM-DD")
    return parsed


def _range(start, end):
    a, b = _day(start, 'start'), _day(end, 'end')
    if a >= b:
        raise ValueError('start must precede exclusive end')


def _connect(database):
    # database is a server-owned configuration value, never a model argument.
    path = Path(database).resolve()
    con = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=5)
    con.row_factory = sqlite3.Row
    con.execute('PRAGMA query_only=ON')
    return con


def monthly_sales(database, start, end):
    """Return ledger revenue, gross profit, expenses and orders by month."""
    _range(start, end)
    sql = '''
      WITH ledger AS (
        SELECT substr(day,1,7) AS month, SUM(revenue) AS revenue,
               SUM(cost) AS cogs, SUM(quantity) AS units
        FROM financial_ledger WHERE day >= ? AND day < ? GROUP BY substr(day,1,7)
      ), expenses AS (
        SELECT substr(day,1,7) AS month, SUM(amount) AS amount
        FROM operating_expenses WHERE day >= ? AND day < ? GROUP BY substr(day,1,7)
      ), order_counts AS (
        SELECT substr(day,1,7) AS month, COUNT(*) AS order_count
        FROM orders WHERE day >= ? AND day < ? GROUP BY substr(day,1,7)
      )
      SELECT l.month,l.revenue,l.cogs,l.units,
             l.revenue-l.cogs AS gross_profit,
             COALESCE(e.amount,0) AS operating_expenses,
             l.revenue-l.cogs-COALESCE(e.amount,0) AS operating_profit_before_interest_tax,
             COALESCE(o.order_count,0) AS orders
      FROM ledger l LEFT JOIN expenses e USING(month) LEFT JOIN order_counts o USING(month)
      ORDER BY l.month
    '''
    with _connect(database) as con:
        rows = [dict(r) for r in con.execute(sql, (start,end,start,end,start,end))]
    return dict(tool='admin.sales.monthly',source='financial_ledger + operating_expenses + orders',
                period=dict(start_inclusive=start,end_exclusive=end),currency='VND',rows=rows,
                formulas=dict(revenue='SUM(financial_ledger.revenue), sale and return entries netted',
                              gross_profit='revenue - COGS',
                              operating_profit_before_interest_tax='gross_profit - operating_expenses'),
                caveat='Missing ledger dates are not assumed to mean zero sales; operating profit excludes interest and tax.')


def rank_products(database, start, end, *, by='revenue', limit=10):
    """Rank SKUs by net ledger revenue, units, or gross profit for a period."""
    _range(start, end)
    if by not in ('revenue', 'units', 'gross_profit'):
        raise ValueError('by must be revenue, units, or gross_profit')
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError('limit must be an integer from 1 to 100')
    order = {'revenue':'net_revenue DESC, sku ASC',
             'units':'net_units DESC, sku ASC',
             'gross_profit':'gross_profit DESC, sku ASC'}[by]
    sql = f'''WITH totals AS (
       SELECT sku,SUM(revenue) net_revenue,SUM(quantity) net_units,
              SUM(revenue)-SUM(cost) gross_profit
       FROM financial_ledger WHERE day >= ? AND day < ? GROUP BY sku
     ) SELECT t.sku,p.name,p.category,t.net_revenue,t.net_units,t.gross_profit
       FROM totals t LEFT JOIN products p USING(sku) ORDER BY {order} LIMIT ?'''
    with _connect(database) as con:
        rows = [dict(r) for r in con.execute(sql,(start,end,limit))]
    return dict(tool='admin.sales.product_rank',source='financial_ledger joined to products',
                period=dict(start_inclusive=start,end_exclusive=end),ranked_by=by,limit=limit,
                currency='VND',rows=rows,
                caveat='Return ledger entries are netted against sales; ranking is descriptive and does not account for current stock or causality.')


def inventory_snapshot(database, as_of=None, *, limit=100):
    """Return latest available daily inventory snapshot per SKU on/before date."""
    if as_of is not None:
        _day(as_of,'as_of')
    if type(limit) is not int or not 1 <= limit <= 500:
        raise ValueError('limit must be an integer from 1 to 500')
    cutoff = as_of or '9999-12-31'
    sql = '''WITH latest AS (
       SELECT sku,MAX(day) day FROM inventory_daily WHERE day <= ? GROUP BY sku
     ) SELECT i.day,i.sku,p.name,p.category,i.quantity,i.value
       FROM latest l JOIN inventory_daily i ON i.sku=l.sku AND i.day=l.day
       LEFT JOIN products p ON p.sku=i.sku ORDER BY i.quantity ASC,i.sku ASC LIMIT ?'''
    with _connect(database) as con:
        rows = [dict(r) for r in con.execute(sql,(cutoff,limit))]
        snapshot_day = max((r['day'] for r in rows), default=None)
    return dict(tool='admin.sales.inventory_snapshot',source='inventory_daily latest snapshot per SKU',
                as_of=as_of,latest_snapshot_day=snapshot_day,currency='VND',rows=rows,
                caveat='Snapshot may be older than as_of; value is the source inventory valuation, not a recommended purchase quantity.')


def get_schema(database):
    """Describe allowlisted business tables, columns and observed date coverage."""
    allowed = ('orders','order_items','products','financial_ledger','returns',
               'inventory_daily','operating_expenses','monthly_pnl')
    with _connect(database) as con:
        available = {r['name']:r['type'] for r in con.execute(
            "SELECT name,type FROM sqlite_master WHERE type IN ('table','view')")}
        result=[]
        for name in allowed:
            if name not in available:
                continue
            columns=[dict(name=r['name'],type=r['type']) for r in con.execute(f'PRAGMA table_info("{name}")')]
            date_col='day' if any(c['name']=='day' for c in columns) else None
            if date_col:
                coverage=dict(con.execute(f'SELECT MIN(day),MAX(day) FROM "{name}"').fetchone())
                coverage={'first':next(iter(coverage.values())),'last':list(coverage.values())[-1]}
            else:
                coverage=None
            result.append(dict(name=name,kind=available[name],columns=columns,date_coverage=coverage))
    return dict(tool='admin.data.schema',tables=result,source='configured business SQLite database',
                privacy='Customer identifiers and customer profile values are not returned.')


def profile_data(database):
    """Summarize missing values, duplicate keys and simple numeric outliers."""
    table_keys={'orders':('id',),'order_items':('id',),'products':('sku',),
                'financial_ledger':('id',),'returns':('id',),
                'inventory_daily':('day','sku')}
    with _connect(database) as con:
        out=[]
        present={r['name'] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for table,keys in table_keys.items():
            if table not in present: continue
            cols=[r['name'] for r in con.execute(f'PRAGMA table_info("{table}")')]
            row_count=con.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
            missing={c:con.execute(f'SELECT COUNT(*) FROM "{table}" WHERE "{c}" IS NULL').fetchone()[0]
                     for c in cols}
            key_expr=','.join(f'"{k}"' for k in keys)
            duplicate_count=con.execute(f'SELECT COUNT(*) FROM (SELECT {key_expr} FROM "{table}" GROUP BY {key_expr} HAVING COUNT(*)>1)').fetchone()[0]
            numeric={}
            for col in cols:
                info=next(r for r in con.execute(f'PRAGMA table_info("{table}")') if r['name']==col)
                if any(t in info['type'].upper() for t in ('INT','REAL','NUM','DEC')):
                    lo,hi,avg=con.execute(f'SELECT MIN("{col}"),MAX("{col}"),AVG("{col}") FROM "{table}"').fetchone()
                    numeric[col]=dict(min=lo,max=hi,mean=avg)
            out.append(dict(table=table,rows=row_count,missing=missing,duplicate_key_groups=duplicate_count,numeric_ranges=numeric))
    return dict(tool='admin.data.profile',tables=out,source='configured business SQLite database',
                caveat='Numeric ranges are descriptive; statistical outlier classification needs a reviewed domain rule.')


def query_sales(database, metric, group_by, start, end, *, category=None, channel=None, limit=100):
    """Run a bounded allowlisted sales aggregation; no model-written SQL."""
    _range(start,end)
    metrics={'revenue':'SUM(l.revenue)','gross_profit':'SUM(l.revenue-l.cost)',
             'units':'SUM(l.quantity)','orders':'COUNT(DISTINCT o.id)'}
    groups={'month':'substr(l.day,1,7)','sku':'l.sku','category':'p.category','channel':'o.channel'}
    if metric not in metrics or group_by not in groups: raise ValueError('Unsupported metric or group_by')
    if type(limit) is not int or not 1<=limit<=500: raise ValueError('limit must be 1..500')
    sql=f'''SELECT {groups[group_by]} AS group_value,{metrics[metric]} AS value
      FROM financial_ledger l LEFT JOIN products p ON p.sku=l.sku
      LEFT JOIN returns r ON l.kind='return' AND r.id=l.id
      LEFT JOIN order_items i ON i.id=CASE WHEN l.kind='sale' THEN l.id ELSE r.item_id END
      LEFT JOIN orders o ON o.id=i.order_id
      WHERE l.day>=? AND l.day<? AND (? IS NULL OR p.category=?) AND (? IS NULL OR o.channel=?)
      GROUP BY group_value ORDER BY value DESC,group_value LIMIT ?'''
    with _connect(database) as con:
        # An unknown filter value must not read as "0 sales": name the values that exist instead.
        for column,value,table in (('category',category,'products'),('channel',channel,'orders')):
            if value is not None:
                known=[r[0] for r in con.execute(f'SELECT DISTINCT {column} FROM {table} ORDER BY 1')]
                if value not in known:
                    raise ValueError(f'unknown {column} {value!r}; use one of: '+', '.join(known))
        rows=[dict(r) for r in con.execute(sql,(start,end,category,category,channel,channel,limit))]
    return dict(tool='admin.sales.query',source='financial_ledger with allowlisted dimensions',metric=metric,
                group_by=group_by,period=dict(start_inclusive=start,end_exclusive=end),filters={'category':category,'channel':channel},rows=rows)


def kpi_summary(database, start, end):
    """Compute period KPIs and compare with equal-length prior and year-ago windows."""
    _range(start,end)
    a,b=date.fromisoformat(start),date.fromisoformat(end)
    span=(b-a).days
    def totals(x,y):
        with _connect(database) as con:
            row=con.execute('''SELECT COALESCE(SUM(revenue),0) revenue,COALESCE(SUM(cost),0) cost,
              COALESCE(SUM(quantity),0) units FROM financial_ledger WHERE day>=? AND day<?''',(x,y)).fetchone()
            orders=con.execute('SELECT COUNT(*) FROM orders WHERE day>=? AND day<?',(x,y)).fetchone()[0]
            returned=con.execute('SELECT COALESCE(SUM(quantity),0) FROM returns WHERE day>=? AND day<?',(x,y)).fetchone()[0]
        revenue,cost,units=row['revenue'],row['cost'],row['units']
        return dict(revenue=revenue,gross_profit=revenue-cost,orders=orders,
                    average_order_value=(revenue/orders if orders else None),
                    returned_units=returned,net_units=units,
                    return_unit_rate=(abs(returned)/max(units+abs(returned),1)*100))
    current=totals(start,end)
    prior_a=a.fromordinal(a.toordinal()-span);prior=totals(prior_a.isoformat(),start)
    try:
        year_a=a.replace(year=a.year-1);year_b=b.replace(year=b.year-1)
        year_ago=totals(year_a.isoformat(),year_b.isoformat())
    except ValueError:
        year_ago=None
    return dict(tool='admin.sales.kpi_summary',source='financial_ledger + orders + returns',
                period=dict(start_inclusive=start,end_exclusive=end),current=current,
                previous_equal_days=prior,year_ago=year_ago,
                caveat='Comparisons use equal calendar-day windows; incomplete data coverage and seasonal effects are not inferred.')


def top_bottom(database, dimension, metric, start, end, *, limit=5):
    """Return best and weakest categories, brands, or SKUs by one metric."""
    _range(start,end)
    dims={'sku':'l.sku','category':'p.category','brand':'json_extract(f.record_json,"$.brand")'}
    mets={'revenue':'SUM(l.revenue)','gross_profit':'SUM(l.revenue-l.cost)','units':'SUM(l.quantity)'}
    if dimension not in dims or metric not in mets: raise ValueError('Unsupported dimension or metric')
    if type(limit) is not int or not 1<=limit<=50: raise ValueError('limit must be 1..50')
    sql=f'''WITH agg AS (SELECT {dims[dimension]} label,{mets[metric]} value FROM financial_ledger l
       LEFT JOIN products p ON p.sku=l.sku LEFT JOIN product_facts f ON f.sku=l.sku
       WHERE l.day>=? AND l.day<? GROUP BY label HAVING label IS NOT NULL)
       SELECT label,value FROM agg ORDER BY value DESC,label LIMIT ?'''
    with _connect(database) as con:
        all_rows=[dict(r) for r in con.execute(sql,(start,end,5000))]
    return dict(tool='admin.sales.top_bottom',source='financial_ledger + product dimensions',dimension=dimension,metric=metric,
                period=dict(start_inclusive=start,end_exclusive=end),top=all_rows[:limit],bottom=list(reversed(all_rows[-limit:])),
                caveat='Bottom ranks include only groups with ledger activity in the selected period.')


def inventory_status(database, as_of=None, *, limit=100):
    """Show latest SKU inventory and recent sales velocity when available."""
    snapshot=inventory_snapshot(database,as_of,limit=500)
    rows=snapshot['rows']
    if not rows: return dict(tool='admin.sales.inventory_status',rows=[],snapshot_day=None,caveat='No inventory snapshots found.')
    cutoff=snapshot['latest_snapshot_day']
    start=date.fromisoformat(cutoff).fromordinal(date.fromisoformat(cutoff).toordinal()-29).isoformat()
    with _connect(database) as con:
        velocity={r['sku']:r['units'] for r in con.execute('''SELECT sku,SUM(quantity) units FROM financial_ledger
            WHERE day>=? AND day<=? GROUP BY sku''',(start,cutoff))}
    for row in rows:
        per_day=max(velocity.get(row['sku'],0),0)/30
        row['units_sold_last_30_days']=velocity.get(row['sku'],0)
        row['days_of_inventory']=(row['quantity']/per_day if per_day>0 else None)
    return dict(tool='admin.sales.inventory_status',source='inventory_daily + financial_ledger',
                latest_snapshot_day=cutoff,rows=rows[:limit],
                caveat='Days of inventory uses trailing 30-day net ledger units; null means no positive velocity. Does not constitute a reorder recommendation.')


def clean_data(database, *, strategy='preview'):
    """Report safe cleanup candidates; never changes the configured source DB."""
    if strategy!='preview':
        raise ValueError('Only preview is supported; import and cleanup must use a separate staging copy.')
    profile=profile_data(database)
    suggestions=[]
    for table in profile['tables']:
        if table['duplicate_key_groups']:
            suggestions.append(dict(table=table['table'],issue='duplicate_key_groups',count=table['duplicate_key_groups'],action='quarantine for review; do not auto-delete'))
        for col,count in table['missing'].items():
            if count:
                suggestions.append(dict(table=table['table'],issue='missing_values',column=col,count=count,action='review required; no imputation performed'))
    return dict(tool='admin.data.clean_preview',mode='preview_only',source='configured business SQLite database',
                findings=suggestions,changes_applied=0,
                caveat='No SKU, brand, category, currency, or null values were modified. Import/cleaning requires a staging dataset and human approval.')


def plot_chart(database, chart_type, metric, group_by, start, end, *, output_directory, category=None):
    """Create a PNG from a bounded deterministic query result."""
    if chart_type not in ('line','bar'):
        raise ValueError('chart_type must be line or bar')
    if chart_type=='line' and group_by!='month':
        raise ValueError('line charts require month grouping')
    result=query_sales(database,metric,group_by,start,end,category=category,limit=500)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import hashlib,json
    from pathlib import Path
    digest=hashlib.sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()[:16]
    directory=Path(output_directory).resolve();directory.mkdir(parents=True,exist_ok=True)
    path=directory/f'sales-{chart_type}-{metric}-{digest}.png'
    labels=[str(row['group_value']) for row in result['rows']]
    values=[row['value'] for row in result['rows']]
    fig,ax=plt.subplots(figsize=(9,4.8))
    if chart_type=='line': ax.plot(labels,values,marker='o')
    else: ax.bar(labels,values)
    ax.set_title(f'{metric} by {group_by} | source data')
    ax.set_xlabel(group_by);ax.set_ylabel('VND' if metric in ('revenue','gross_profit') else metric)
    ax.tick_params(axis='x',rotation=35)
    fig.tight_layout();fig.savefig(path,dpi=140);plt.close(fig)
    return dict(tool='admin.sales.plot',artifact=str(path),chart_type=chart_type,metric=metric,
                group_by=group_by,points=len(labels),period=result['period'],source=result['source'])
