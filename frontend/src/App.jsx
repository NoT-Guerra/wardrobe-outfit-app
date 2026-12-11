import { useCallback, useEffect, useState } from "react";

import { api } from "./api.js";
import Composer from "./components/Composer.jsx";
import Suggestions from "./components/Suggestions.jsx";
import Wardrobe from "./components/Wardrobe.jsx";

const TABS = [
  ["wardrobe", "👕 Wardrobe"],
  ["compose", "🎨 Compose"],
  ["suggest", "✨ Suggest"],
];

export default function App() {
  const [tab, setTab] = useState("wardrobe");
  const [items, setItems] = useState([]);
  const [error, setError] = useState(null);

  const refresh = useCallback(() => {
    api.items().then(setItems).catch((e) => setError(e.message));
  }, []);

  useEffect(refresh, [refresh]);

  return (
    <div className="app">
      <header>
        <h1>Wardrobe</h1>
        <nav>
          {TABS.map(([id, label]) => (
            <button key={id} className={tab === id ? "active" : ""} onClick={() => setTab(id)}>
              {label}
            </button>
          ))}
        </nav>
      </header>
      {error && (
        <p className="error" role="alert">
          {error} <button onClick={() => setError(null)}>×</button>
        </p>
      )}
      <main>
        {tab === "wardrobe" && <Wardrobe items={items} onChange={refresh} onError={setError} />}
        {tab === "compose" && <Composer items={items} onError={setError} />}
        {tab === "suggest" && <Suggestions items={items} onError={setError} />}
      </main>
    </div>
  );
}
