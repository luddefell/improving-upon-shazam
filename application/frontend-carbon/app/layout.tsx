import "./globals.scss";
import type { ReactNode } from "react";

export const metadata = {
  title: "Song Detective — Explainable music identification",
  description: "A model-first music understanding system using joint audio-language embeddings, zero-shot inference, and explainable identity evidence.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
