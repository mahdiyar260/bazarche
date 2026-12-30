import "@fontsource-variable/vazirmatn";
import "./style.css";
const title = "بازارچه | هر حجره، یک قصه";
const description =
  "در راسته‌های بازارچه بگرد، دست‌سازه‌ها و سوغات شهرهای ایران را پیدا کن و از حجره‌دارها خرید کن.";
const image = "/bazarche-share.jpg";
export const metadata = {
  metadataBase: new URL("https://bazarche-mn2i.onrender.com"),
  title,
  description,
  openGraph: {
    type: "website",
    locale: "fa_IR",
    siteName: "بازارچه",
    url: "/",
    title,
    description,
    images: [
      {
        url: image,
        width: 1200,
        height: 630,
        type: "image/jpeg",
        alt: "نشان بازارچه میان طاق‌های بازار و نگارگری حجره‌داران",
      },
    ],
  },
  twitter: { card: "summary_large_image", title, description, images: [image] },
};
export default function Layout({ children }) {
  return (
    <html lang="fa" dir="rtl">
      <body>{children}</body>
    </html>
  );
}
