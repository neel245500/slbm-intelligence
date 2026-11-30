import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SLBM INTELLIGENCE — Institutional Securities Lending & Opportunity Surveillance",
  description: "Smart Securities Lending. Intelligent Portfolio Opportunities. Institutional terminal for multi-client stock portfolios, NSE SLBM surveillance, liquidity analysis and alert dispatching.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="bg-[#070B14] text-[#F1F5F9] antialiased selection:bg-indigo-500 selection:text-white">
        {children}
      </body>
    </html>
  );
}
