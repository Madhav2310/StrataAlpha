import type { Metadata } from "next";

import "./globals.css";

import { Sidebar } from "@/components/layout/sidebar";



export const metadata: Metadata = {

  title: "StrataAlpha | Equity Research Intelligence",

  description:

    "AI-powered multi-agent platform for investment thesis research, evidence gathering, and portfolio diagnostics",

};



export default function RootLayout({

  children,

}: {

  children: React.ReactNode;

}) {

  return (

    <html lang="en" className="dark">

      <body className="flex h-screen overflow-hidden bg-[#0a0e1a]">

        <Sidebar />

        <main className="flex-1 overflow-hidden relative">

          <div className="absolute inset-0 bg-hero-glow pointer-events-none opacity-40" />

          <div className="relative z-10 h-full">{children}</div>

        </main>

      </body>

    </html>

  );

}


