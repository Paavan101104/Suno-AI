
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SunoAI — Your YouTube Knowledge Assistant",
  description:
    "Understand, explore and ask questions about YouTube videos using AI.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
