import { useEffect, useRef, useState } from "react";
import { getMenu, createProduct, updateProduct, deleteProduct } from "../api.js";
import { supabase } from "../supabase.js";
import { getSession } from "../auth.js";

const EMPTY_PRODUCT = {
  name: "",
  description: "",
  price: 0,
  available: true,
  image_url: null,
  category: "",
};
const MAX_IMAGE_SIZE = 3 * 1024 * 1024;
const ALLOWED_IMAGE_TYPES = ["image/png", "image/jpeg"];

export default function MenuPage() {
  const [products, setProducts] = useState([]);
  const [newProduct, setNewProduct] = useState(EMPTY_PRODUCT);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(true);
  const [photoFile, setPhotoFile] = useState(null);
  const [photoPreview, setPhotoPreview] = useState("");
  const [uploading, setUploading] = useState(false);
  const photoInput = useRef(null);
  const [editingId, setEditingId] = useState(null);

  const loadMenu = () => {
    getMenu().then((items) => { setProducts(items); setError(null); })
      .catch((err) => setError(err.message)).finally(() => setLoading(false));
  };

  useEffect(() => {
    loadMenu();
  }, []);

  useEffect(() => () => {
    if (photoPreview.startsWith("blob:")) URL.revokeObjectURL(photoPreview);
  }, [photoPreview]);

  const selectPhoto = (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    if (!ALLOWED_IMAGE_TYPES.includes(file.type)) {
      setError("Selecciona una imagen PNG, JPG o JPEG.");
      event.target.value = "";
      return;
    }
    if (file.size > MAX_IMAGE_SIZE) {
      setError("La fotografía no debe superar 3 MB.");
      event.target.value = "";
      return;
    }
    setError(null);
    setNotice("");
    setPhotoFile(file);
    setPhotoPreview(URL.createObjectURL(file));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError(null);
    setUploading(true);
    try {
      let imageUrl = null;
      if (photoFile) {
        const session = getSession();
        if (!session?.restaurantId) throw new Error("No se pudo identificar el restaurante.");
        const extension = photoFile.type === "image/png" ? "png" : "jpg";
        const path = `${session.restaurantId}/products/${crypto.randomUUID()}.${extension}`;
        const { error: uploadError } = await supabase.storage
          .from("restaurant-product-images")
          .upload(path, photoFile, {
            contentType: photoFile.type,
            upsert: false,
          });
        if (uploadError) throw new Error(uploadError.message);
        const { data } = supabase.storage
          .from("restaurant-product-images")
          .getPublicUrl(path);
        imageUrl = data.publicUrl;
      }

      if (editingId) {
        await updateProduct(editingId, {
          ...newProduct,
          price: Number(newProduct.price),
          image_url: imageUrl || newProduct.image_url,
        });
      } else {
        await createProduct({
          ...newProduct,
          price: Number(newProduct.price),
          image_url: imageUrl,
        });
      }
      setNewProduct(EMPTY_PRODUCT);
      setNotice(editingId ? "Producto actualizado." : "Producto creado.");
      setEditingId(null);
      setPhotoFile(null);
      setPhotoPreview("");
      if (photoInput.current) photoInput.current.value = "";
      loadMenu();
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  };

  return (
    <section className="menu-admin">
      <div className="section-heading">
        <div className="eyebrow">CATÁLOGO DEL RESTAURANTE</div>
        <h2>Menú</h2>
        <p>Administra los productos que pueden pedir tus clientes.</p>
      </div>

      {error && <p className="public-error-inline">{error}</p>}
      {notice && <p className="success-notice" role="status">{notice}</p>}

      <form onSubmit={handleSubmit} className="menu-admin-form">
        <div className="product-photo-upload">
          <button
            type="button"
            onClick={() => photoInput.current?.click()}
            aria-label="Cargar fotografía del producto"
          >
            {photoPreview ? (
              <img src={photoPreview} alt="Vista previa del producto" />
            ) : (
              <span>＋<small>Fotografía</small></span>
            )}
          </button>
          <input
            ref={photoInput}
            type="file"
            accept="image/png,image/jpeg,.jpg,.jpeg"
            onChange={selectPhoto}
            hidden
          />
          <small>PNG o JPG · máx. 3 MB</small>
        </div>

        <div className="menu-fields">
          <label>
            Nombre
            <input
              value={newProduct.name}
              onChange={(event) => setNewProduct({ ...newProduct, name: event.target.value })}
              placeholder="Nombre del producto"
              required
            />
          </label>
          <label>
            Categoría
            <input value={newProduct.category || ""} maxLength={80}
              onChange={(event) => setNewProduct({ ...newProduct, category: event.target.value })}
              placeholder="Ej. Bebidas" />
          </label>
          <label>
            Descripción
            <textarea
              value={newProduct.description}
              onChange={(event) => setNewProduct({ ...newProduct, description: event.target.value })}
              placeholder="Ingredientes o descripción"
            />
          </label>
          <div className="menu-field-row">
            <label>
              Precio
              <input
                type="number"
                min="0"
                step="0.01"
                value={newProduct.price}
                onChange={(event) => setNewProduct({ ...newProduct, price: event.target.value })}
                required
              />
            </label>
            <label className="availability-check">
              <input
                type="checkbox"
                checked={newProduct.available}
                onChange={(event) => setNewProduct({ ...newProduct, available: event.target.checked })}
              />
              Disponible
            </label>
          </div>
          <button type="submit" className="primary-button" disabled={uploading}>
            {uploading ? "Guardando..." : editingId ? "Guardar cambios" : "Agregar producto"}
          </button>
          {editingId && (
            <button
              type="button"
              className="secondary-button"
              onClick={() => {
                setEditingId(null);
                setNewProduct(EMPTY_PRODUCT);
                setPhotoFile(null);
                setPhotoPreview("");
              }}
            >
              Cancelar edición
            </button>
          )}
        </div>
      </form>

      {loading ? <div className="public-loading">Cargando productos...</div> : products.length === 0 ? (
        <div className="public-empty menu-admin-empty">
          <h3>Aún no hay productos</h3>
          <p>Agrega el primero para hacerlo visible en el menú público.</p>
        </div>
      ) : (
        <div className="menu-admin-grid">
          {products.map((product) => (
            <article className="menu-admin-card" key={product.id}>
              <div className="menu-admin-card-image">
                {product.image_url ? (
                  <img src={product.image_url} alt={product.name} />
                ) : (
                  <span>✦</span>
                )}
              </div>
              <div>
                <span className={product.available ? "available" : "unavailable"}>
                  {product.available ? "Disponible" : "No disponible"}
                </span>
                <h3>{product.name}</h3>
                {product.category && <small>{product.category}</small>}
                <p>{product.description || "Sin descripción"}</p>
                <strong>${Number(product.price).toFixed(2)}</strong>
                <div className="menu-admin-actions">
                  <button
                    type="button"
                    onClick={() => {
                      setEditingId(product.id);
                      setPhotoFile(null);
                      if (photoInput.current) photoInput.current.value = "";
                      setNewProduct({
                        name: product.name,
                        description: product.description || "",
                        price: product.price,
                        available: product.available,
                        image_url: product.image_url || null,
                        category: product.category || "",
                      });
                      setPhotoPreview(product.image_url || "");
                    }}
                  >
                    Editar
                  </button>
                  <button
                    type="button"
                    className="danger"
                    onClick={async () => {
                      if (!window.confirm(`¿Eliminar "${product.name}"?`)) return;
                      try {
                        await deleteProduct(product.id);
                        setNotice("Producto eliminado.");
                        loadMenu();
                      } catch (err) {
                        setError(err.message);
                      }
                    }}
                  >
                    Eliminar
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
