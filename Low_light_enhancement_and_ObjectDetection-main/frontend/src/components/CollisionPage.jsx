import { useState } from "react";
import axios from "axios";
import UploadBox from "./UploadBox";
import ResultPanel from "./ResultPanel";
import MetricCard from "./MetricCard";

const MAX_MB = 10;
const ALLOWED_TYPES = ["image/jpeg", "image/png"];

const STYLES = {
  high: { dot: "bg-red-500", text: "text-red-300" },
  caution: { dot: "bg-orange-400", text: "text-orange-300" },
};

export default function CollisionPage() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  function handleFile(f) {
    setError("");
    setResult(null);
    if (!ALLOWED_TYPES.includes(f.type)) {
      setError("Please choose a JPG or PNG image.");
      return;
    }
    if (f.size > MAX_MB * 1024 * 1024) {
      setError(`Image is too large. Maximum size is ${MAX_MB} MB.`);
      return;
    }
    setFile(f);
    setPreview(URL.createObjectURL(f));
  }

  async function handleCheck() {
    if (!file) {
      setError("Please upload an image first.");
      return;
    }
    setLoading(true);
    setError("");
    setResult(null);

    const formData = new FormData();
    formData.append("image", file);

    try {
      const res = await axios.post("/api/collision", formData);
      setResult(res.data);
    } catch (err) {
      if (err.response) {
        setError(err.response.data?.error || "Server error. Check the Flask terminal.");
      } else {
        setError("Cannot reach the backend. Is Flask running?");
      }
    } finally {
      setLoading(false);
    }
  }

  function handleClear() {
    setFile(null);
    setPreview(null);
    setResult(null);
    setError("");
  }

  return (
    <section className="mx-auto mt-10 max-w-5xl rounded-3xl border border-white/10 bg-white/5 p-6 md:p-8">
      <div className="mb-6 border-b border-white/10 pb-4 text-center">
        <h2 className="text-2xl font-semibold">Collision Risk Warning</h2>
        <p className="mt-1 text-sm text-slate-400">
          Upload a road image to check for pedestrians and vehicles that are close.
        </p>
      </div>

      <UploadBox preview={preview} onFile={handleFile} />

      {error && (
        <p className="mt-4 rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-center text-red-300">
          {error}
        </p>
      )}

      <div className="mt-6 flex flex-wrap justify-center gap-4">
        <button
          onClick={handleCheck}
          disabled={!file || loading}
          className="rounded-lg bg-violet-600 px-6 py-3 font-medium hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-40"
        >
          ⚠ {loading ? "Checking..." : "Check Collision Risk"}
        </button>
        <button
          onClick={handleClear}
          disabled={loading}
          className="rounded-lg border border-white/10 bg-slate-800 px-6 py-3 font-medium hover:bg-slate-700 disabled:opacity-40"
        >
          Clear
        </button>
      </div>

      {loading && (
        <div className="mt-8 flex flex-col items-center gap-3 text-slate-300">
          <div className="h-10 w-10 animate-spin rounded-full border-4 border-violet-400 border-t-transparent" />
          <p>Enhancing, detecting objects and measuring proximity...</p>
        </div>
      )}

      {result && (
        <div className="mx-auto mt-10 max-w-2xl space-y-4">
          <ResultPanel title="Collision Risk (on enhanced image)" src={result.image} />

          <div className="flex justify-center gap-4 text-xs text-slate-300">
            <span className="flex items-center gap-1">
              <span className="inline-block h-3 w-3 rounded bg-red-500" /> High risk
            </span>
            <span className="flex items-center gap-1">
              <span className="inline-block h-3 w-3 rounded bg-orange-400" /> Caution
            </span>
            <span className="flex items-center gap-1">
              <span className="inline-block h-3 w-3 rounded bg-green-500" /> Safe
            </span>
          </div>

          <div className="rounded-xl border border-white/10 bg-black/30 p-4 text-sm">
            {result.items.length > 0 ? (
              <ul className="space-y-2">
                {result.items.map((it, i) => (
                  <li key={i} className={`flex items-center gap-2 ${STYLES[it.level].text}`}>
                    <span className={`inline-block h-2.5 w-2.5 rounded-full ${STYLES[it.level].dot}`} />
                    {it.text}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-center text-slate-400">No close pedestrians or vehicles detected.</p>
            )}
            
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <MetricCard
              label="High-Risk Objects" unit="objects" value={result.high}
              ideal="0 close objects directly in the driving path"
              good={result.high === 0}
            />
            <MetricCard
              label="Caution Objects" unit="objects" value={result.caution}
              ideal="0 close objects beside or in the path"
              good={result.caution === 0}
            />
            <MetricCard label="Objects Checked" unit="objects" value={result.checked} />
            <MetricCard label="Check Time" unit="s" value={result.time} ideal="lower is better" />
          </div>
        </div>
      )}
    </section>
  );
}