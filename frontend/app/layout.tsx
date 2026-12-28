import type { Metadata, Viewport } from "next";
import { Baloo_2, Geist, Kalam } from "next/font/google";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

// Headings.
const baloo = Baloo_2({
  variable: "--font-baloo",
  subsets: ["latin"],
});

// The student's own handwriting. Interface text stays in Geist.
const kalam = Kalam({
  variable: "--font-kalam",
  weight: ["400", "700"],
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "Aditi: ask any question, from KG to JEE",
  description: "Paste a question from any subject and class. Aditi answers it, checks the calculation a second way, explains it for your class, and then helps you do it yourself.",
};

export const viewport: Viewport = {
  themeColor: "#ffc21f",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      data-look="day"
      className={`${geistSans.variable} ${baloo.variable} ${kalam.variable} h-full antialiased`}
      style={{ colorScheme: "light" }}
    >
      <body className="flex min-h-full flex-col">{children}</body>
    </html>
  );
}
