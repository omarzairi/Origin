import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Origin",
  description: "AI-native engineering orchestration.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
