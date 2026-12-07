// import ResultPanel from "./ResultPanel";

// // Same plasma colours as the backend colour map
// const FAR = "#0d0887";
// const MEDIUM = "#cc4778";
// const NEAR = "#f0f921";

// export default function DepthSection({ depth, classes, counts }) {
//   const total = counts ? counts.far + counts.medium + counts.near : 0;
//   const pct = (n) => (total ? ((100 * n) / total).toFixed(1) : "0.0");

//   const cards = counts
//     ? [
//         { label: "Far", value: counts.far, color: FAR },
//         { label: "Medium", value: counts.medium, color: MEDIUM },
//         { label: "Near", value: counts.near, color: NEAR },
//       ]
//     : [];

//   return (
//     <section className="mt-10">
//       <h2 className="text-2xl font-semibold mb-4">Depth Estimation</h2>

//       <div className="grid gap-4 md:grid-cols-2">
//         {/* Smooth depth map with a colour bar */}
//         <div>
//           <ResultPanel title="Depth Map" src={depth} />
//           <div className="mt-2 px-1">
//             <div
//               className="h-3 rounded"
//               style={{ background: `linear-gradient(to right, ${FAR}, ${MEDIUM}, ${NEAR})` }}
//             />
//             <div className="mt-1 flex justify-between text-xs text-slate-400">
//               <span>Far</span>
//               <span>Near</span>
//             </div>
//           </div>
//         </div>

//         {/* Near / Medium / Far map with a legend */}
//         <div>
//           <ResultPanel title="Near / Medium / Far" src={classes} />
//           <div className="mt-2 flex justify-center gap-4 text-xs text-slate-300">
//             {[
//               ["Far", FAR],
//               ["Medium", MEDIUM],
//               ["Near", NEAR],
//             ].map(([name, color]) => (
//               <span key={name} className="flex items-center gap-1">
//                 <span className="inline-block h-3 w-3 rounded" style={{ background: color }} />
//                 {name}
//               </span>
//             ))}
//           </div>
//         </div>
//       </div>

//       {/* Pixel counts */}
//       {counts && (
//         <div className="mt-4 grid grid-cols-3 gap-4">
//           {cards.map((c) => (
//             <div key={c.label} className="rounded-xl border border-white/10 bg-black/30 p-4 text-center">
//               <p className="text-sm text-slate-400">{c.label} pixels</p>
//               <p className="mt-1 text-2xl font-bold" style={{ color: c.color === FAR ? "#8b7bff" : c.color }}>
//                 {c.value.toLocaleString()}
//               </p>
//               <p className="text-xs text-slate-500">{pct(c.value)}% of image</p>
//             </div>
//           ))}
//         </div>
//       )}
//     </section>
//   );
// }
import ResultPanel from "./ResultPanel";

// Same plasma colours as the backend colour map
const FAR = "#0d0887";
const MEDIUM = "#cc4778";
const NEAR = "#f0f921";

export default function DepthSection({ depth, classes, counts }) {
  const total = counts ? counts.far + counts.medium + counts.near : 0;
  const pct = (n) => (total ? ((100 * n) / total).toFixed(1) : "0.0");

  const cards = counts
    ? [
        { label: "Far", value: counts.far, color: "#8b7bff" },
        { label: "Medium", value: counts.medium, color: MEDIUM },
        { label: "Near", value: counts.near, color: NEAR },
      ]
    : [];

  return (
    <>
      {/* Smooth depth map with a colour bar */}
      <div>
        <ResultPanel title="Depth Map" src={depth} />
        <div className="mt-2 px-1">
          <div
            className="h-2 rounded"
            style={{ background: `linear-gradient(to right, ${FAR}, ${MEDIUM}, ${NEAR})` }}
          />
          <div className="mt-1 flex justify-between text-xs text-slate-400">
            <span>Far</span>
            <span>Near</span>
          </div>
        </div>
      </div>

      {/* Near / Medium / Far map with a legend and pixel counts */}
      <div>
        <ResultPanel title="Depth Levels (Near / Medium / Far)" src={classes} />
        <div className="mt-2 flex justify-center gap-4 text-xs text-slate-300">
          {[
            ["Far", FAR],
            ["Medium", MEDIUM],
            ["Near", NEAR],
          ].map(([name, color]) => (
            <span key={name} className="flex items-center gap-1">
              <span className="inline-block h-3 w-3 rounded" style={{ background: color }} />
              {name}
            </span>
          ))}
        </div>

        {counts && (
          <div className="mt-3 grid grid-cols-3 gap-3">
            {cards.map((c) => (
              <div key={c.label} className="rounded-xl border border-white/10 bg-black/30 p-3 text-center">
                <p className="text-xs text-slate-400">{c.label} pixels</p>
                <p className="mt-1 text-lg font-bold" style={{ color: c.color }}>
                  {c.value.toLocaleString()}
                </p>
                <p className="text-xs text-slate-500">{pct(c.value)}%</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </>
  );
}