import "@fontsource-variable/vazirmatn";
import "./style.css";
export const metadata = {
  title: "بازارچه | بازار محصولات محلی",
  description: "خرید مستقیم از غرفه‌های بازارچه",
};
export default function Layout({ children }) {
  return (
    <html lang="fa" dir="rtl">
      <body>{children}</body>
    </html>
  );
}
