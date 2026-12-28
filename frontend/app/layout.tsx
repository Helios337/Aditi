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
  title: "Aditi: find the line where it went wrong",
  description: "Aditi reads your maths working, finds the first step that breaks, and helps you fix it yourself.",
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
