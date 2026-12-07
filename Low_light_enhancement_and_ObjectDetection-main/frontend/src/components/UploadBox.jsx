import { useRef, useState } from "react";

export default function UploadBox({ preview, onFile }) {
  const inputRef = useRef(null);
  const [dragging, setDragging] = useState(false);

  function handleDrop(e) {
    e.preventDefault();
    setDragging(false);
    if (e.dataTransfer.files[0]) onFile(e.dataTransfer.files[0]);
  }

  return (
    <div
      onClick={() => inputRef.current.click()}
      onDragOver={(e) => {
        e.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      className={`flex min-h-72 cursor-pointer items-center justify-center rounded-xl border-2 border-dashed p-4 transition ${
        dragging ? "border-violet-400 bg-violet-500/10" : "border-white/20 bg-black/40"
      }`}
    >
      <input
        ref={inputRef}
        type="file"
        accept="image/png, image/jpeg"
        className="hidden"
        onChange={(e) => e.target.files[0] && onFile(e.target.files[0])}
      />
      {preview ? (
        <img src={preview} alt="Preview" className="max-h-96 rounded-lg object-contain" />
      ) : (
        <div className="text-center text-slate-400">
          <p className="text-4xl mb-2">🌙</p>
          <p>Click or drag a low-light image here</p>
          <p className="text-sm mt-1">JPG or PNG, up to 10 MB</p>
        </div>
      )}
    </div>
  );
}