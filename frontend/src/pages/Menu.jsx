import { useEffect, useState } from "react";
import { getMenu, createProduct } from "../api.js";

const EMPTY_PRODUCT = { name: "", description: "", price: 0, available: true };

export default function MenuPage() {
  const [products, setProducts] = useState([]);
  const [newProduct, setNewProduct] = useState(EMPTY_PRODUCT);
  const [error, setError] = useState(null);

  const loadMenu = () => {
    getMenu().then(setProducts).catch((err) => setError(err.message));
  };

  useEffect(() => {
    loadMenu();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    await createProduct({ ...newProduct, price: Number(newProduct.price) });
    setNewProduct(EMPTY_PRODUCT);
    loadMenu();
  };

  if (error) return <p className="error">Error: {error} (¿el backend está corriendo?)</p>;

  return (
    <section>
      <div className="section-heading">
        <h2>Menú</h2>
        <p>Lo que ve el cliente cuando escribe "menú" por WhatsApp.</p>
      </div>

      <form onSubmit={handleSubmit} className="menu-form">
        <input
          placeholder="Nombre del producto"
          value={newProduct.name}
          onChange={(e) => setNewProduct({ ...newProduct, name: e.target.value })}
          required
        />
        <input
          placeholder="Precio"
          type="number"
          step="0.01"
          value={newProduct.price}
          onChange={(e) => setNewProduct({ ...newProduct, price: e.target.value })}
          required
        />
        <button type="submit">Agregar producto</button>
      </form>

      <ul className="menu-list">
        {products.map((p) => (
          <li key={p.id}>
            {p.name} — ${p.price.toFixed(2)} {!p.available && "(no disponible)"}
          </li>
        ))}
      </ul>
    </section>
  );
}
