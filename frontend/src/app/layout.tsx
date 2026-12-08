import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "TechnoStore360 | Global Price Intelligence",
  description: "Multi-Region Competitive Price Intelligence & Dynamic Pricing Dashboard",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="antialiased min-h-screen">{children}</body>
    </html>
  );
}
