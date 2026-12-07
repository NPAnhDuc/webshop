import React, { useState, useEffect } from 'react';
import {
  Package,
  Plus,
  Search,
  Edit2,
  Trash2,
  Download,
  Filter,
  RefreshCw,
  X
} from 'lucide-react';
import { fetchAdminProducts, createAdminProduct, updateAdminProduct, deleteAdminProduct, formatProductImageUrl, DEFAULT_PRODUCT_FALLBACK_IMAGE } from '../../services/api';

export const ProductManagement: React.FC = () => {
  const [products, setProducts] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('all');
  const [showAddModal, setShowAddModal] = useState(false);
  const [editingProduct, setEditingProduct] = useState<any | null>(null);

  const [formData, setFormData] = useState({
    name: '',
    categorySlug: 'laptop',
    brandName: 'ASUS',
    price: 15000000,
    originalPrice: 18000000,
    discountPercent: 15,
    imageUrl: 'https://images.unsplash.com/photo-1587202372775-e229f172b9d7?w=600&auto=format&fit=crop&q=80',
    description: '',
    isHot: true,
    hasInstallment0: true,
    initialQty: 15,
    specs: {
      cpu_model: 'Intel Core i5',
      ram_gb: 16,
      ram_type: 'DDR5',
      storage_gb: 512,
      gpu_model: 'RTX 4060',
      vram_gb: 8,
      panel: 'IPS',
      refresh_hz: 144,
      socket: 'LGA1700',
      chipset: 'B760',
      tdp_w: 65
    }
  });

  const loadData = () => {
    setLoading(true);
    fetchAdminProducts()
      .then(data => setProducts(data))
      .catch(err => console.error(err))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreateProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.name || !formData.price) return;
    try {
      await createAdminProduct(formData);
      setShowAddModal(false);
      loadData();
    } catch (err) {
      console.error(err);
    }
  };

  const handleUpdateProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingProduct) return;
    try {
      await updateAdminProduct(editingProduct.id, editingProduct);
      setEditingProduct(null);
      loadData();
    } catch (err) {
      console.error(err);
    }
  };

  const handleDeleteProduct = async (id: string, name: string) => {
    if (window.confirm(`Bạn có chắc chắn muốn xóa sản phẩm "${name}" khỏi hệ thống?`)) {
      try {
        await deleteAdminProduct(id);
        loadData();
      } catch (err) {
        console.error(err);
      }
    }
  };

  const exportToCSV = () => {
    const headers = ['Mã ID', 'Tên Sản Phẩm', 'Danh Mục', 'Hãng', 'Giá Bán', 'Giá Gốc', 'Tồn Kho', 'Trạng Thái'];
    const rows = filteredProducts.map(p => [
      p.id,
      `"${p.name.replace(/"/g, '""')}"`,
      p.categorySlug,
      p.brandName,
      p.price,
      p.originalPrice || p.price,
      p.availableQty || 0,
      p.stockStatus || 'in_stock'
    ]);

    const csvContent = 'data:text/csv;charset=utf-8,\uFEFF' + [headers.join(','), ...rows.map(e => e.join(','))].join('\n');
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', encodedUri);
    link.setAttribute('download', `techstore_products_${new Date().toISOString().slice(0, 10)}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const filteredProducts = products.filter(p => {
    const matchesSearch = p.name.toLowerCase().includes(search.toLowerCase()) || p.brandName.toLowerCase().includes(search.toLowerCase());
    const matchesCategory = categoryFilter === 'all' || p.categorySlug === categoryFilter;
    return matchesSearch && matchesCategory;
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-rule">
        <div>
          <h2 className="text-xl font-bold text-ink tracking-tight flex items-center gap-2">
            <Package className="w-5 h-5 text-accent" />
            <span>Quản lý sản phẩm</span>
          </h2>
          <p className="text-xs text-muted mt-0.5 num">
            Tổng số: <strong className="text-ink">{products.length}</strong> mặt hàng trong danh mục
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={exportToCSV}
            className="min-h-[36px] px-3.5 py-1.5 bg-surface border border-field-border hover:bg-paper-2 rounded-input text-xs font-medium text-ink inline-flex items-center gap-1.5 transition-colors cursor-pointer"
          >
            <Download className="w-3.5 h-3.5 text-muted" />
            <span>Xuất CSV</span>
          </button>

          <button
            type="button"
            onClick={() => setShowAddModal(true)}
            className="min-h-[36px] px-4 py-1.5 bg-accent hover:bg-accent-hover text-accent-ink rounded-input text-xs font-semibold inline-flex items-center gap-1.5 transition-colors cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            <span>Thêm sản phẩm</span>
          </button>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="bg-surface border border-rule rounded-card p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="relative flex-1 max-w-md">
          <Search className="w-4 h-4 text-muted absolute left-3 top-2.5 pointer-events-none" />
          <input
            type="text"
            value={search}
            onChange={e => setSearch(e.target.value)}
            aria-label="Tìm sản phẩm theo tên hoặc hãng"
            placeholder="Tìm theo tên máy, hãng, mã sản phẩm…"
            className="w-full min-h-[36px] pl-9 pr-3 py-1.5 bg-surface border border-field-border focus:border-accent rounded-input text-xs text-ink placeholder:text-muted"
          />
        </div>

        <div className="flex items-center gap-1.5 overflow-x-auto scrollbar-none">
          <Filter className="w-3.5 h-3.5 text-muted flex-shrink-0" />
          {[
            { id: 'all', label: 'Tất cả' },
            { id: 'laptop', label: 'Laptop' },
            { id: 'pc', label: 'PC Gaming' },
            { id: 'cpu', label: 'CPU' },
            { id: 'vga', label: 'VGA' },
            { id: 'mainboard', label: 'Mainboard' },
            { id: 'ram', label: 'RAM' },
            { id: 'ssd', label: 'SSD' },
            { id: 'monitor', label: 'Màn hình' }
          ].map(c => (
            <button
              key={c.id}
              type="button"
              onClick={() => setCategoryFilter(c.id)}
              className={`min-h-[32px] px-3 py-1 rounded-input text-xs font-medium whitespace-nowrap transition-colors cursor-pointer border ${
                categoryFilter === c.id
                  ? 'bg-accent text-accent-ink border-accent'
                  : 'bg-surface text-ink-2 border-rule hover:border-field-border hover:bg-paper'
              }`}
            >
              {c.label}
            </button>
          ))}
          <button
            type="button"
            onClick={loadData}
            title="Tải lại"
            aria-label="Tải lại danh mục sản phẩm"
            className="min-w-[34px] min-h-[34px] inline-flex items-center justify-center rounded-input border border-field-border hover:bg-paper-2 text-ink-2 transition-colors cursor-pointer flex-shrink-0"
          >
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Product Table */}
      <div className="bg-surface border border-rule rounded-card overflow-hidden">
        {loading ? (
          <div className="p-12 text-center text-xs text-muted">Đang tải danh mục sản phẩm…</div>
        ) : filteredProducts.length === 0 ? (
          <div className="p-12 text-center text-xs text-muted">Không tìm thấy sản phẩm phù hợp.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-paper-2 border-b border-rule text-xs font-semibold text-ink-2">
                <tr>
                  <th className="py-2.5 px-4">Sản phẩm</th>
                  <th className="py-2.5 px-3">Danh mục &amp; hãng</th>
                  <th className="py-2.5 px-3 text-right">Giá bán</th>
                  <th className="py-2.5 px-3 text-right">Tồn khả dụng</th>
                  <th className="py-2.5 px-3">Ghi chú</th>
                  <th className="py-2.5 px-4 text-right">Thao tác</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-rule text-ink">
                {filteredProducts.map((p, idx) => (
                  <tr key={p.id} className="hover:bg-paper transition-colors">
                    <td className="py-2.5 px-4 flex items-center gap-3">
                      <img
                        src={formatProductImageUrl(p.imageUrl)}
                        alt={p.name}
                        onError={(e) => {
                          e.currentTarget.onerror = null;
                          e.currentTarget.src = DEFAULT_PRODUCT_FALLBACK_IMAGE;
                        }}
                        className="w-10 h-10 object-contain rounded-input border border-rule bg-surface p-0.5 flex-shrink-0"
                        loading={idx === 0 ? 'eager' : 'lazy'}
                        fetchPriority={idx === 0 ? 'high' : undefined}
                      />
                      <div className="min-w-0 max-w-sm">
                        <p className="font-semibold text-ink truncate" title={p.name}>
                          {p.name}
                        </p>
                        <div className="flex flex-wrap items-center gap-1.5 mt-0.5 text-[11px] text-muted">
                          {p.specs.cpu_model && <span>{p.specs.cpu_model}</span>}
                          {p.specs.socket && <span>{p.specs.socket}</span>}
                          {p.specs.vram_gb && <span>{p.specs.vram_gb}GB VRAM</span>}
                          {p.specs.panel && <span>{p.specs.panel}</span>}
                        </div>
                      </div>
                    </td>

                    <td className="py-2.5 px-3">
                      <span className="font-medium text-ink block">{p.categorySlug}</span>
                      <span className="text-[11px] text-muted">{p.brandName}</span>
                    </td>

                    <td className="py-2.5 px-3 text-right num whitespace-nowrap">
                      <p className="font-semibold text-ink">
                        {new Intl.NumberFormat('vi-VN').format(p.price)}₫
                      </p>
                      {p.originalPrice && p.originalPrice > p.price && (
                        <p className="text-[11px] text-muted line-through">
                          {new Intl.NumberFormat('vi-VN').format(p.originalPrice)}₫
                        </p>
                      )}
                    </td>

                    {(() => {
                      const qty = typeof p.availableQty === 'number' ? p.availableQty : 0;
                      const stockTone =
                        qty <= 0
                          ? 'text-danger font-semibold'
                          : qty <= 3
                            ? 'text-warn font-semibold'
                            : 'text-ink font-medium';
                      const stockLabel = qty <= 0 ? ' (Hết hàng)' : qty <= 3 ? ' (Sắp hết)' : '';
                      return (
                        <td className="py-2.5 px-3 text-right num whitespace-nowrap">
                          <span className={stockTone}>
                            {qty} chiếc{stockLabel}
                          </span>
                        </td>
                      );
                    })()}

                    {(() => {
                      const notes = [
                        p.isHot ? 'Nổi bật' : null,
                        p.hasInstallment0 ? 'Trả góp 0%' : null
                      ].filter(Boolean);
                      return (
                        <td className="py-2.5 px-3 text-xs text-muted whitespace-nowrap">
                          {notes.length > 0 ? notes.join(', ') : '—'}
                        </td>
                      );
                    })()}

                    <td className="py-2.5 px-4 text-right whitespace-nowrap">
                      <div className="inline-flex items-center gap-1">
                        <button
                          type="button"
                          onClick={() => setEditingProduct({ ...p })}
                          aria-label={`Sửa ${p.name}`}
                          className="min-w-[32px] min-h-[32px] inline-flex items-center justify-center hover:bg-paper-2 rounded-input text-ink-2 transition-colors cursor-pointer"
                          title="Chỉnh sửa sản phẩm"
                        >
                          <Edit2 className="w-3.5 h-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDeleteProduct(p.id, p.name)}
                          aria-label={`Xóa ${p.name}`}
                          className="min-w-[32px] min-h-[32px] inline-flex items-center justify-center hover:bg-danger-bg rounded-input text-danger transition-colors cursor-pointer"
                          title="Xóa sản phẩm"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Add Product Modal */}
      {showAddModal && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 bg-ink/40 flex items-center justify-center p-4 overflow-y-auto">
          <div className="bg-surface rounded-card max-w-2xl w-full p-6 border border-rule space-y-4 my-8">
            <div className="flex items-center justify-between border-b border-rule pb-3">
              <h3 className="text-sm font-semibold text-ink flex items-center gap-2">
                <Plus className="w-4 h-4 text-accent" />
                <span>Thêm sản phẩm mới</span>
              </h3>
              <button
                type="button"
                onClick={() => setShowAddModal(false)}
                aria-label="Đóng cửa sổ"
                className="min-w-[32px] min-h-[32px] inline-flex items-center justify-center rounded-input text-muted hover:text-ink hover:bg-paper-2 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleCreateProduct} className="space-y-4 text-xs">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="sm:col-span-2">
                  <label className="block font-semibold text-ink-2 mb-1">Tên sản phẩm *</label>
                  <input
                    type="text"
                    required
                    value={formData.name}
                    onChange={e => setFormData({ ...formData, name: e.target.value })}
                    placeholder="VD: Laptop Asus TUF Gaming A15 FA506NF…"
                    className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border rounded-input focus:border-accent text-ink"
                  />
                </div>

                <div>
                  <label className="block font-semibold text-ink-2 mb-1">Ngành hàng</label>
                  <select
                    value={formData.categorySlug}
                    onChange={e => setFormData({ ...formData, categorySlug: e.target.value })}
                    className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border rounded-input focus:border-accent text-ink"
                  >
                    <option value="laptop">Laptop</option>
                    <option value="pc">PC Gaming</option>
                    <option value="cpu">CPU Vi xử lý</option>
                    <option value="vga">VGA Card đồ họa</option>
                    <option value="mainboard">Mainboard</option>
                    <option value="ram">RAM</option>
                    <option value="ssd">Ổ cứng SSD</option>
                    <option value="psu">Nguồn PSU</option>
                    <option value="case">Vỏ Case</option>
                    <option value="monitor">Màn hình</option>
                  </select>
                </div>

                <div>
                  <label className="block font-semibold text-ink-2 mb-1">Thương hiệu</label>
                  <input
                    type="text"
                    value={formData.brandName}
                    onChange={e => setFormData({ ...formData, brandName: e.target.value })}
                    placeholder="VD: ASUS, MSI, Intel, Lenovo…"
                    className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border rounded-input focus:border-accent text-ink"
                  />
                </div>

                <div>
                  <label className="block font-semibold text-ink-2 mb-1">Giá bán (VND) *</label>
                  <input
                    type="number"
                    required
                    value={formData.price}
                    onChange={e => setFormData({ ...formData, price: Number(e.target.value) })}
                    className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border rounded-input focus:border-accent text-ink num"
                  />
                </div>

                <div>
                  <label className="block font-semibold text-ink-2 mb-1">Giá gốc niêm yết (VND)</label>
                  <input
                    type="number"
                    value={formData.originalPrice}
                    onChange={e => setFormData({ ...formData, originalPrice: Number(e.target.value) })}
                    className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border rounded-input focus:border-accent text-ink num"
                  />
                </div>

                <div className="sm:col-span-2">
                  <label className="block font-semibold text-ink-2 mb-1">Đường dẫn ảnh sản phẩm</label>
                  <input
                    type="text"
                    value={formData.imageUrl}
                    onChange={e => setFormData({ ...formData, imageUrl: e.target.value })}
                    className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border rounded-input focus:border-accent text-ink"
                  />
                  {formData.imageUrl && (
                    <div className="mt-2 flex items-center gap-3 p-2 bg-paper rounded-input border border-rule">
                      <img
                        src={formatProductImageUrl(formData.imageUrl)}
                        alt="Xem trước ảnh"
                        onError={(e) => {
                          e.currentTarget.onerror = null;
                          e.currentTarget.src = DEFAULT_PRODUCT_FALLBACK_IMAGE;
                        }}
                        className="w-12 h-12 object-contain rounded-input bg-surface p-1 border border-rule shrink-0"
                      />
                      <span className="text-[11px] text-muted">Xem trước ảnh đại diện sản phẩm</span>
                    </div>
                  )}
                </div>

                <div>
                  <label className="block font-semibold text-ink-2 mb-1">Số lượng nhập đầu</label>
                  <input
                    type="number"
                    value={formData.initialQty}
                    onChange={e => setFormData({ ...formData, initialQty: Number(e.target.value) })}
                    className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border rounded-input focus:border-accent text-ink num"
                  />
                </div>

                <div className="flex items-center gap-4 pt-4">
                  <label className="flex items-center gap-1.5 cursor-pointer font-medium text-ink">
                    <input
                      type="checkbox"
                      checked={formData.isHot}
                      onChange={e => setFormData({ ...formData, isHot: e.target.checked })}
                      className="rounded border-field-border text-accent"
                    />
                    <span>Nổi bật</span>
                  </label>

                  <label className="flex items-center gap-1.5 cursor-pointer font-medium text-ink">
                    <input
                      type="checkbox"
                      checked={formData.hasInstallment0}
                      onChange={e => setFormData({ ...formData, hasInstallment0: e.target.checked })}
                      className="rounded border-field-border text-accent"
                    />
                    <span>Hỗ trợ trả góp 0%</span>
                  </label>
                </div>
              </div>

              <div className="pt-3 border-t border-rule flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="min-h-[36px] px-4 py-1.5 bg-surface border border-field-border hover:bg-paper-2 rounded-input font-medium text-ink-2 cursor-pointer"
                >
                  Hủy
                </button>
                <button
                  type="submit"
                  className="min-h-[36px] px-4 py-1.5 bg-accent hover:bg-accent-hover text-accent-ink rounded-input font-semibold cursor-pointer"
                >
                  Lưu sản phẩm
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Edit Product Modal */}
      {editingProduct && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 bg-ink/40 flex items-center justify-center p-4 overflow-y-auto">
          <div className="bg-surface rounded-card max-w-xl w-full p-6 border border-rule space-y-4 my-8">
            <div className="flex items-center justify-between border-b border-rule pb-3">
              <h3 className="text-sm font-semibold text-ink flex items-center gap-2">
                <Edit2 className="w-4 h-4 text-accent" />
                <span>Chỉnh sửa thông tin sản phẩm</span>
              </h3>
              <button
                type="button"
                onClick={() => setEditingProduct(null)}
                aria-label="Đóng cửa sổ"
                className="min-w-[32px] min-h-[32px] inline-flex items-center justify-center rounded-input text-muted hover:text-ink hover:bg-paper-2 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleUpdateProduct} className="space-y-4 text-xs">
              <div>
                <label className="block font-semibold text-ink-2 mb-1">Tên sản phẩm</label>
                <input
                  type="text"
                  required
                  value={editingProduct.name}
                  onChange={e => setEditingProduct({ ...editingProduct, name: e.target.value })}
                  className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border rounded-input focus:border-accent text-ink"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-ink-2 mb-1">Giá bán (VND)</label>
                  <input
                    type="number"
                    required
                    value={editingProduct.price}
                    onChange={e => setEditingProduct({ ...editingProduct, price: Number(e.target.value) })}
                    className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border rounded-input focus:border-accent text-ink num"
                  />
                </div>

                <div>
                  <label className="block font-semibold text-ink-2 mb-1">Giá gốc (VND)</label>
                  <input
                    type="number"
                    value={editingProduct.originalPrice || ''}
                    onChange={e => setEditingProduct({ ...editingProduct, originalPrice: Number(e.target.value) })}
                    className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border rounded-input focus:border-accent text-ink num"
                  />
                </div>
              </div>

              <div>
                <label className="block font-semibold text-ink-2 mb-1">Số lượng tồn kho thực tế</label>
                <input
                  type="number"
                  value={editingProduct.stockQty !== undefined ? editingProduct.stockQty : (editingProduct.variants?.[0]?.inventory?.qtyOnHand ?? editingProduct.availableQty ?? 0)}
                  onChange={e => setEditingProduct({ ...editingProduct, stockQty: Number(e.target.value) })}
                  className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border rounded-input focus:border-accent text-ink num"
                />
              </div>

              <div className="flex items-center gap-4 pt-1">
                <label className="flex items-center gap-1.5 cursor-pointer font-medium text-ink">
                  <input
                    type="checkbox"
                    checked={editingProduct.isHot || false}
                    onChange={e => setEditingProduct({ ...editingProduct, isHot: e.target.checked })}
                    className="rounded border-field-border text-accent"
                  />
                  <span>Nổi bật</span>
                </label>

                <label className="flex items-center gap-1.5 cursor-pointer font-medium text-ink">
                  <input
                    type="checkbox"
                    checked={editingProduct.hasInstallment0 || false}
                    onChange={e => setEditingProduct({ ...editingProduct, hasInstallment0: e.target.checked })}
                    className="rounded border-field-border text-accent"
                  />
                  <span>Hỗ trợ trả góp 0%</span>
                </label>
              </div>

              <div className="pt-3 border-t border-rule flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setEditingProduct(null)}
                  className="min-h-[36px] px-4 py-1.5 bg-surface border border-field-border hover:bg-paper-2 rounded-input font-medium text-ink-2 cursor-pointer"
                >
                  Hủy
                </button>
                <button
                  type="submit"
                  className="min-h-[36px] px-4 py-1.5 bg-accent hover:bg-accent-hover text-accent-ink rounded-input font-semibold cursor-pointer"
                >
                  Lưu thay đổi
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
