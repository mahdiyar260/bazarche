import { ImagePlus } from "lucide-react";
import { useState } from "react";
import { api, num } from "./api";

export default function Gallery({ product, change }) {
  const [selected, select] = useState(null);
  const images = product.images || [];
  const current = images.includes(selected) ? selected : images[0];
  const path = "products/" + product.id + "/images";
  const url = path + "/" + current?.split("/").pop().split(".")[0];
  return (
    <div className="gallery">
      {current && (
        <img className="portrait" src={current} alt={product.title} />
      )}
      {images.length > 1 && (
        <div className="thumbnails">
          {images.map((src, i) => (
            <button
              key={src}
              type="button"
              aria-pressed={src === current}
              onClick={() => select(src)}
            >
              <img src={src} alt={"نگارهٔ " + num(i + 1)} />
            </button>
          ))}
        </div>
      )}
      {change && (
        <>
          {current && (
            <div className="row">
              {current === images[0] ? (
                <b>نگارهٔ اصلی</b>
              ) : (
                <button
                  onClick={() => change(() => api(url + "/primary", "PUT"))}
                >
                  تصویر اصلی شود
                </button>
              )}
              <button
                onClick={() =>
                  confirm("این تصویر حذف شود؟") &&
                  change(() => api(url, "DELETE"))
                }
              >
                حذف تصویر
              </button>
            </div>
          )}
          <label className="pick-photo">
            <span>
              <ImagePlus size={19} /> افزودن نگاره‌ها
            </span>
            <small>هر تصویر تا ۵ مگابایت</small>
            <input
              type="file"
              multiple
              accept="image/jpeg,image/png,image/webp"
              onChange={(e) => {
                const files = Array.from(e.target.files);
                e.target.value = "";
                change(async (update) => {
                  for (const file of files) {
                    const body = new FormData();
                    body.append("file", file);
                    update(await api(path, "POST", body));
                  }
                });
              }}
            />
          </label>
        </>
      )}
    </div>
  );
}
