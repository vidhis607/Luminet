import { useState } from "react";
import axios from "axios";
import UploadBox from "./components/UploadBox";
import ResultPanel from "./components/ResultPanel";
import MetricCard from "./components/MetricCard";
import DepthSection from "./components/DepthSection";
import CollisionPage from "./components/CollisionPage";
import DatasetPicker from "./components/DatasetPicker";

const MAX_MB = 10;
const ALLOWED_TYPES = ["image/jpeg", "image/png"];

// Builds the metric cards. The grid has 2 columns, so each pair of cards
// below sits side by side on one row.
function buildMetrics(m) {
  const has = (v) => v !== null && v !== undefined;
  const wellExposed = (v) => (has(v) ? v >= 100 && v <= 140 : null);
  const detailed = (v) => (has(v) ? v >= 6.5 : null);

  return [
    // Row 1: speed and objects
    {
      label: "Pipeline Speed", unit: "FPS", value: m.fps,
      ideal: "24 to 30+ frames/s for real-time",
      good: has(m.fps) ? m.fps >= 24 : null,
    },
    {
      label: "Objects Detected", unit: "objects", value: m.objects_after,
    },
    // Row 2: Zero-DCE speed and total time
    {
      label: "Zero-DCE Speed", unit: "FPS", value: m.enhance_fps,
      ideal: "24 to 30+ frames/s for real-time",
      good: has(m.enhance_fps) ? m.enhance_fps >= 24 : null,
    },
    {
      label: "Total Time", unit: "s", value: m.total_time,
      ideal: "lower is better; under 0.04 s per frame for real-time",
      good: has(m.total_time) ? m.total_time <= 0.04 : null,
    },
    // Row 3: brightness comparison
    {
      label: "Brightness (Original)", unit: "/ 255", value: m.brightness_before,
      ideal: "about 100 to 140 (well exposed)",
      good: wellExposed(m.brightness_before),
    },
    {
      label: "Brightness (Enhanced)", unit: "/ 255", value: m.brightness_after,
      ideal: "about 100 to 140 (well exposed)",
      good: wellExposed(m.brightness_after),
    },
    // Row 4: entropy comparison
    {
      label: "Entropy (Original)", unit: "bits", value: m.entropy_before,
      ideal: "higher = more detail; natural images 6.5 to 7.5 (max 8)",
      good: detailed(m.entropy_before),
    },
    {
      label: "Entropy (Enhanced)", unit: "bits", value: m.entropy_after,
      ideal: "higher = more detail; natural images 6.5 to 7.5 (max 8)",
      good: detailed(m.entropy_after),
    },
  ];
}

export default function App() {
  const [tab, setTab] = useState("upload"); // "upload" or "dataset"
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [selectedName, setSelectedName] = useState(""); // highlighted dataset image
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  // Checks type and size. Returns true if the file is acceptable.
  function validate(f) {
    if (!ALLOWED_TYPES.includes(f.type)) {
      setError("Please choose a JPG or PNG image.");
      return false;
    }
    if (f.size > MAX_MB * 1024 * 1024) {
      setError(`Image is too large. Maximum size is ${MAX_MB} MB.`);
      return false;
    }
    return true;
  }

  function handleFile(f) {
    setError("");
    setResult(null);
    if (!validate(f)) return;
    setSelectedName("");
    setFile(f);
    setPreview(URL.createObjectURL(f));
  }

  // Called by the dataset tab with the chosen image
  function handlePick(f, name) {
    setError("");
    setResult(null);
    setFile(f);
    setPreview(URL.createObjectURL(f));
    setSelectedName(name);
  }

  // Sends the image to Flask and stores the response.
  async function handleProcess() {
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
      const res = await axios.post("/api/process", formData);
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

  function handleReset() {
    setFile(null);
    setPreview(null);
    setSelectedName("");
    setResult(null);
    setError("");
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#1b1636] via-[#0f1224] to-[#0a0d1a] text-white px-4 py-10">
      {/* Header */}
      <header className="text-center mb-8">
        <h1 className="text-5xl font-bold bg-gradient-to-r from-violet-400 to-blue-400 bg-clip-text text-transparent">
          Luminet
        </h1>
        <p className="mt-2 text-slate-300">
          Low Light Enhancement using Zero-DCE, Edge Detection, Depth Estimation and YOLO
        </p>
      </header>

      {/* Main card */}
      <main className="max-w-5xl mx-auto rounded-3xl border border-white/10 bg-white/5 p-6 md:p-8">
        {/* Tabs */}
        <div className="mb-6 flex gap-2 border-b border-white/10 pb-4">
          {[
            ["upload", "⬆ Upload Image"],
            ["dataset", "🗂 Dataset"],
          ].map(([id, label]) => (
            <button
              key={id}
              onClick={() => setTab(id)}
              className={`rounded-lg px-4 py-2 transition ${
                tab === id ? "bg-white/10 text-violet-300" : "text-slate-400 hover:text-slate-200"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        {tab === "upload" ? (
          <UploadBox preview={preview} onFile={handleFile} />
        ) : (
          <>
            <DatasetPicker selected={selectedName} onPick={handlePick} />
            {selectedName && (
              <p className="mt-4 text-center text-sm text-emerald-400">Selected: {selectedName}</p>
            )}
          </>
        )}

        {/* Error message */}
        {error && (
          <p className="mt-4 rounded-lg bg-red-500/10 border border-red-500/30 px-4 py-3 text-red-300 text-center">
            {error}
          </p>
        )}

        {/* Buttons */}
        <div className="mt-6 flex flex-wrap justify-center gap-4">
          <button
            onClick={handleProcess}
            disabled={!file || loading}
            className="rounded-lg bg-emerald-700 px-6 py-3 font-medium hover:bg-emerald-600 disabled:opacity-40 disabled:cursor-not-allowed"
          >
            ▷ {loading ? "Processing..." : "Process"}
          </button>
          <button
            onClick={handleReset}
            disabled={loading}
            className="rounded-lg border border-white/10 bg-slate-800 px-6 py-3 font-medium hover:bg-slate-700 disabled:opacity-40"
          >
            Try Again
          </button>
        </div>

        {/* Loading spinner */}
        {loading && (
          <div className="mt-8 flex flex-col items-center gap-3 text-slate-300">
            <div className="h-10 w-10 animate-spin rounded-full border-4 border-violet-400 border-t-transparent" />
            <p>Enhancing, detecting edges, estimating depth...</p>
          </div>
        )}

        {/* Results: one column, every image the same size */}
        {result && (
          <section className="mt-10">
            <h2 className="text-2xl font-semibold mb-4 text-center">Results</h2>

            {result.warnings?.length > 0 && (
              <div className="mx-auto mb-4 max-w-2xl rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-sm text-amber-200">
                {result.warnings.map((w, i) => (
                  <p key={i}>{w}</p>
                ))}
              </div>
            )}

            <div className="mx-auto max-w-2xl space-y-6">
              <ResultPanel title="1. Original" src={preview} />
              <ResultPanel title="2. Enhanced (Zero-DCE)" src={result.enhanced} />
              <ResultPanel title="3. Edge Detection" src={result.edges} />
              <ResultPanel title="4. Object Detection (YOLO)" src={result.detected} />

              <DepthSection
                depth={result.depth}
                classes={result.depth_classes}
                counts={result.depth_counts}
              />
            </div>

            <h2 className="mt-10 mb-4 text-2xl font-semibold text-center">Metrics</h2>
            <div className="mx-auto grid max-w-3xl grid-cols-2 gap-4">
              {buildMetrics(result.metrics).map((m) => (
                <MetricCard key={m.label} {...m} />
              ))}
            </div>
            <p className="mt-4 text-center text-xs text-slate-500">
              Green = meets the ideal value. Amber = below it. Speeds are measured on CPU, excluding model loading.
            </p>
          </section>
        )}
      </main>

      {/* Separate collision warning section with its own upload */}
      <CollisionPage />
    </div>
  );
}