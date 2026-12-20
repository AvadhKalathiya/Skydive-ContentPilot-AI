import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Skydive ContentPilot AI",
  description: "Voice-controlled local-first autonomous content creation platform",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-canvas text-ink antialiased">{children}</body>
    </html>
  );
}
