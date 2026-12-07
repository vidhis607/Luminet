import { useEffect, useState } from "react";
import axios from "axios";

// Shows the dataset images. Clicking one loads it and hands it to the page.
export default function DatasetPicker({ selected, onPick }) {
  const [names, setNames] = useState(null); // null = still loading
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");

  useEffect(() => {
    axios
      .get("/api/dataset")
      .then((res) => setNames(res.data.pairs))
      .catch(() => {
        setError("Cannot reach the backend. Is Flask running?");
        setNames([]);
      });
  }, []);

  async function pick(name) {
    setBusy(name);
    setError("");
    try {
      const res = await axios.get(`/api/dataset/image/low/${encodeURIComponent(name)}`, {
        responseType: "blob",
      });
      const file = new File([res.data], name, { type: res.data.type || "image/png" });
      onPick(file, name);
    } catch {
      setError("Could not load that image.");
    } finally {
      setBusy("");
    }
  }

  if (names === null) {
    return <p className="py-10 text-center text-slate-400">Loading dataset...</p>;
  }

  return (
    <div>
      {error && (
        <p className="mb-3 rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-center text-red-300">
          {error}
        </p>
      )}

      {names.length === 0 && !error ? (
        <div className="rounded-xl border border-white/10 bg-black/30 p-6 text-center text-sm text-slate-400">
          <p className="font-medium text-slate-300">No images found.</p>
          <p className="mt-2">
            Put images in <code>backend/dataset/low</code> and <code>backend/dataset/high</code>, with identical
            filenames.
          </p>
        </div>
      ) : (
        <>
          <p className="mb-3 text-sm text-slate-400">
            {names.length} images. Click one to select it, then press Process.
          </p>
          <div className="grid max-h-96 grid-cols-3 gap-3 overflow-y-auto pr-1 sm:grid-cols-4 md:grid-cols-5">
            {names.map((name) => (
              <button
                key={name}
                onClick={() => pick(name)}
                disabled={busy !== ""}
                className={`overflow-hidden rounded-lg border-2 bg-black/40 text-left transition ${
                  selected === name ? "border-violet-400" : "border-transparent hover:border-white/30"
                } disabled:opacity-60`}
              >
                <img
                  src={`/api/dataset/image/low/${encodeURIComponent(name)}`}
                  alt={name}
                  loading="lazy"
                  className="aspect-[3/2] w-full object-cover"
                />
                <p className="truncate px-2 py-1 text-xs text-slate-400">{busy === name ? "Loading..." : name}</p>
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  );
}