import { api } from "../api.js";

export default function ItemCard({ item, onClick, children, compact = false }) {
  return (
    <figure className={`item-card${compact ? " compact" : ""}`} onClick={onClick}>
      <img src={api.imageUrl(item.id)} alt={item.name} loading="lazy" draggable={false} />
      <figcaption>
        <span className="swatch" style={{ background: item.color_hex }} title={item.color_name} />
        {item.name}
      </figcaption>
      {children}
    </figure>
  );
}
