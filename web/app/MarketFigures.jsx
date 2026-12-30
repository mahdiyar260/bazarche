import { useId, useEffect, useRef, useState } from "react";
const flight = [
  [46, 246, 0],
  [46, 245, -6],
  [55, 222, -24],
  [67, 189, -30],
  [79, 147, -34],
  [92, 110, -24],
  [109, 84, -10],
  [133, 69, 2],
  [159, 66, 14],
  [186, 76, 27],
  [212, 96, 44],
  [231, 126, 56],
  [244, 154, -9],
  [246, 161, 5],
  [246, 161, 0],
];
// Coat centre, turban top and lowest shoe in each 200-unit sprite.
// The outstretched vase must not affect centring or scale.
const potterBounds = [
  [94.34, 10.22, 197.24],
  [103.12, 5.08, 194.53],
  [102.93, 5.08, 194.53],
  [102.54, 4.69, 195.7],
  [102.93, 4.69, 196.09],
  [102.54, 4.69, 194.92],
  [102.54, 4.69, 194.53],
  [100.55, 4.97, 197.24],
  [104.1, 4.3, 197.66],
  [98.44, 4.69, 198.05],
  [93.95, 5.08, 198.05],
  [111.33, 3.91, 197.27],
  [104.69, 3.52, 197.27],
  [97.85, 3.52, 197.66],
  [119.61, 6.35, 195.58],
];
const potterTransforms = potterBounds.map(
  ([center, top, bottom]) =>
    `translate(640 88) scale(${214 / (bottom - top)}) translate(${-center} ${-top})`,
);
const arm =
  "M39 92 Q52 85 55 94 L66 112 L72 126 Q78 130 78 142 C89 154 81 170 65 170 C47 170 42 152 51 142 Q51 131 59 125 L57 117 Q41 106 39 92Z";
export default function MarketFigures({ animated }) {
  const id = useId(),
    ref = useRef(null);
  const [frame, setFrame] = useState(animated ? 0 : 14);
  useEffect(() => {
    if (!animated) return;
    // Use the logo's own timeline so replay, throttling and the last pose agree.
    let clock;
    let raf,
      last = -1;
    function tick() {
      clock ??= ref.current.closest("dialog").getAnimations()[0];
      if (!clock) {
        raf = requestAnimationFrame(tick);
        return;
      }
      const next = Math.max(
        0,
        Math.min(14, Math.floor((clock.currentTime - 3160) / 100)),
      );
      if (last !== next) setFrame(next);
      last = next;
      if (next < 14) raf = requestAnimationFrame(tick);
    }
    tick();
    return () => cancelAnimationFrame(raf);
  }, [animated]);
  const [x, y, angle] = flight[frame];
  const flying = frame >= 2 && frame < 12;
  const blink = frame === 6 || frame === 7;
  return (
    <g
      ref={ref}
      data-pose={frame}
      style={animated ? { animation: "appear .28s 2.88s both" } : undefined}
    >
      {Array.from({ length: animated ? 15 : 1 }, (_, i) => {
        const n = animated ? i : 14;
        return (
          <image
            key={n}
            href={`/figures/potter-${n}.webp`}
            visibility={n === frame ? "visible" : "hidden"}
            transform={potterTransforms[n]}
            width="200"
            height="200"
          />
        );
      })}
      <g transform="translate(-29 93) scale(1.09)">
        <clipPath id={id}>
          <path d={arm} />
        </clipPath>
        <clipPath id={id + "face"}>
          <ellipse cx="86" cy="33" rx="14" ry="16" />
        </clipPath>
        <mask
          id={id + "body"}
          maskUnits="userSpaceOnUse"
          x="0"
          y="0"
          width="124"
          height="204"
        >
          <rect width="124" height="204" fill="white" />
          <path d={arm} fill="black" />
        </mask>
        {/* Continue the dress behind the moving sleeve and basket. */}
        <g clipPath={`url(#${id})`}>
          <path fill="#243965" d="M37 92H54L52 126L62 148L73 170H44Z" />
          <path fill="#c38429" d="M59 141L78 143L85 153V171H69Z" />
        </g>
        <image
          href="/figures/woman.webp"
          width="124"
          height="204"
          mask={`url(#${id}body)`}
        />
        <g className="basket-arm">
          <image
            href="/figures/woman.webp"
            width="124"
            height="204"
            clipPath={`url(#${id})`}
          />
        </g>
        <image
          href="/figures/blink.webp"
          width="119"
          height="204"
          x="4"
          clipPath={`url(#${id}face)`}
          visibility={blink ? "visible" : "hidden"}
        />
      </g>
      <g transform={`translate(${x} ${y}) rotate(${angle})`}>
        <image
          href="/figures/flight.webp"
          x="-18"
          y="-25"
          width="36"
          height="35"
          visibility={flying ? "visible" : "hidden"}
        />
        <image
          href="/figures/bird.webp"
          x="-14"
          y="-19"
          width="25"
          height="20"
          visibility={flying ? "hidden" : "visible"}
        />
      </g>
    </g>
  );
}
