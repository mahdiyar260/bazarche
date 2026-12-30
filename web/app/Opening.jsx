"use client";
import MarketFigures from "./MarketFigures";
import { useLayoutEffect, useEffect, useRef, useId } from "react";

// One pen-down gesture per joined group. Each pair of cubic curves
// follows the two edges of the nib from the previous pair of endpoints.
const pace = 0.53;
const letters = [
  {
    text: "با",
    start: 0,
    from: [670, 187, 670, 187],
    segments: [
      [330, [644, 218, 600, 233, 552, 232], [657, 240, 615, 274, 548, 275]],
      [180, [516, 231, 505, 224, 505, 190], [492, 276, 483, 252, 486, 202]],
      [230, [505, 157, 514, 110, 518, 82], [489, 136, 487, 115, 518, 82]],
    ],
    dots: [[585, 304]],
  },
  {
    text: "ز",
    start: 980,
    from: [459, 162, 459, 162],
    segments: [
      [165, [475, 183, 471, 221, 460, 249], [451, 174, 443, 186, 437, 200]],
      [120, [454, 269, 445, 284, 430, 295], [452, 215, 457, 227, 448, 241]],
      [245, [412, 310, 389, 316, 354, 298], [438, 262, 395, 287, 354, 298]],
    ],
    dots: [[458, 122]],
  },
  {
    text: "ا",
    start: 1750,
    from: [414, 95, 414, 95],
    segments: [
      [365, [402, 166, 415, 229, 377, 270], [364, 150, 395, 170, 377, 270]],
    ],
  },
  {
    text: "ر",
    start: 2210,
    from: [362, 176, 362, 176],
    segments: [
      [155, [373, 197, 367, 227, 355, 254], [354, 187, 347, 199, 341, 208]],
      [115, [348, 272, 338, 285, 326, 295], [352, 218, 355, 230, 346, 242]],
      [220, [302, 316, 274, 317, 249, 294], [329, 264, 292, 282, 249, 294]],
    ],
  },
  {
    text: "چه",
    start: 2800,
    from: [190, 210, 190, 210],
    segments: [
      [210, [206, 184, 220, 155, 246, 161], [210, 196, 220, 184, 244, 191]],
      [225, [274, 167, 300, 189, 329, 176], [255, 195, 260, 198, 267, 200]],
      [85, [322, 188, 314, 202, 307, 212], [267, 200, 267, 200, 267, 200]],
      [275, [263, 207, 230, 271, 160, 270], [241, 215, 211, 231, 177, 230]],
      [190, [128, 269, 118, 247, 115, 207], [149, 228, 145, 219, 141, 196]],
      [185, [110, 177, 91, 178, 74, 194], [137, 151, 108, 144, 82, 163]],
      [150, [64, 202, 59, 208, 55, 215], [66, 174, 48, 192, 42, 215]],
      [165, [68, 218, 80, 219, 92, 216], [41, 243, 58, 260, 86, 254]],
      [140, [104, 214, 112, 209, 119, 197], [111, 250, 124, 226, 125, 199]],
    ],
    dots: [
      [226, 286],
      [187, 290],
      [206, 322],
    ],
  },
];

// De Casteljau subdivision keeps the ink already on the page stationary.
// A straight slanted leading edge connects both sides of the brush.
function edge(x, y, [a, b, c, d, e, f], t) {
  const s = 1 - t;
  const u = x * s + a * t,
    v = y * s + b * t;
  const m = s * u + t * (s * a + t * c),
    n = s * v + t * (s * b + t * d);
  return [
    u,
    v,
    m,
    n,
    m * s + t * (s * s * a + 2 * s * t * c + t * t * e),
    n * s + t * (s * s * b + 2 * s * t * d + t * t * f),
  ];
}
function trace(letter, ms) {
  let [x, y, X, Y] = letter.from,
    front = "M" + [x, y],
    back = "";
  for (const [duration, left, right] of letter.segments) {
    if (ms <= 0) break;
    const t = Math.min(1, ms / duration);
    const [a, b, c, d, e, f] = edge(x, y, left, t);
    const [A, B, C, D, E, F] = edge(X, Y, right, t);
    front += "C" + [a, b, c, d, e, f];
    back = "C" + [C, D, A, B, X, Y] + back;
    x = e;
    y = f;
    X = E;
    Y = F;
    ms -= duration;
  }
  return front + "L" + [X, Y] + back + "Z";
}

function Letter({ letter, animated }) {
  const ref = useRef(null);
  const total = letter.segments.reduce((sum, [ms]) => sum + ms, 0);
  useEffect(() => {
    if (!animated) return;
    // Sample the continuous stroke at display resolution; reveal via an SVG mask.
    const steps = Math.ceil(total / 8);
    const frames = Array.from({ length: steps + 1 }, (_, i) => {
      const t = i / steps;
      return {
        d:
          'path("' +
          trace(letter, total * (t - 0.055 * Math.sin(2 * Math.PI * t))) +
          '")',
      };
    });
    if (!CSS.supports("d", 'path("M0 0Z")')) {
      const node = ref.current;
      const start = performance.now() + letter.start * pace;
      let raf;
      function draw(now) {
        const t = Math.max(0, Math.min(1, (now - start) / (total * pace)));
        node.setAttribute(
          "d",
          trace(letter, total * (t - 0.055 * Math.sin(2 * Math.PI * t))),
        );
        if (t < 1) raf = requestAnimationFrame(draw);
      }
      raf = requestAnimationFrame(draw);
      return () => cancelAnimationFrame(raf);
    }
    const motion = ref.current.animate(frames, {
      duration: total * pace,
      delay: letter.start * pace,
      fill: "both",
      easing: "steps(" + steps + ",end)",
    });
    return () => motion.cancel();
  }, [animated, letter, total]);
  const id = useId();
  const shape = trace(letter, total);
  return (
    <g data-letter={letter.text}>
      {animated && (
        <mask
          id={id}
          maskUnits="userSpaceOnUse"
          x="0"
          y="0"
          width="680"
          height="348"
        >
          <path fill="white" ref={ref} d="M0 0Z" />
        </mask>
      )}
      <path d={shape} mask={animated ? "url(#" + id + ")" : undefined} />
      {letter.dots?.map(([x, y], i) => (
        <g key={x} transform={"translate(" + x + " " + y + ")"}>
          <path
            d="M0 -20L19 -4Q21 -2 19 1L0 21L-20 5Z"
            style={
              animated
                ? {
                    animation:
                      "dab 85ms ease-out " +
                      (letter.start + total + 40 + i * 105) * pace +
                      "ms both",
                  }
                : undefined
            }
          />
        </g>
      ))}
    </g>
  );
}

export function Wordmark({ animated = false }) {
  return (
    <svg viewBox="-76 0 811 348" role="img" aria-label="بازارچه" fill="#104918">
      {letters.map((letter) => (
        <Letter key={letter.text} letter={letter} animated={animated} />
      ))}
      <MarketFigures animated={animated} />
    </svg>
  );
}

export default function Opening({ close }) {
  const ref = useRef(null);
  useLayoutEffect(() => {
    const dialog = ref.current;
    dialog.showModal();
    const timer = setTimeout(close, 5200);
    return () => {
      clearTimeout(timer);
      dialog.close();
    };
  }, []);
  return (
    <dialog
      ref={ref}
      className="opening"
      aria-label="خوش‌آمدگویی بازارچه"
      onCancel={close}
    >
      <Wordmark animated />
      <button onClick={close}>رد کردن ←</button>
    </dialog>
  );
}
