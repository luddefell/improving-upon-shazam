import type { Metadata } from "next";
import { headers } from "next/headers";
import "./globals.css";

export async function generateMetadata(): Promise<Metadata> {
  const requestHeaders = await headers();
  const host = requestHeaders.get("host") || "localhost:3000";
  const protocol = host.includes("localhost") ? "http" : "https";
  const base = new URL(`${protocol}://${host}`);
  return {
    metadataBase: base,
    title: "Song Detective — ML for Music Understanding",
    description: "A model-first music understanding system built with MERT, MuQ, and CLAP.",
    openGraph: {
      title: "Teach machines to hear music.",
      description: "MERT, MuQ, and CLAP combine to understand musical structure, similarity, and language.",
      type: "website",
      images: [{ url: new URL("/og.png", base).toString(), width: 1200, height: 630 }],
    },
    twitter: { card: "summary_large_image", title: "Teach machines to hear music.", images: [new URL("/og.png", base).toString()] },
  };
}

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
