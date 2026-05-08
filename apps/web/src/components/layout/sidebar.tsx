"use client";



import { useState, useEffect } from "react";

import { TrendingUp, Wifi, WifiOff } from "lucide-react";

import { checkHealth } from "@/lib/api";



export function Sidebar() {

  const [healthy, setHealthy] = useState<boolean | null>(null);



  useEffect(() => {

    checkHealth()

      .then(() => setHealthy(true))

      .catch(() => setHealthy(false));

  }, []);



  return (

    <aside className="w-[52px] bg-neutral-950/80 border-r border-white/[0.06] flex flex-col items-center py-4">

      {/* Brand */}

      <div className="w-8 h-8 rounded-lg bg-indigo-600 flex items-center justify-center mb-6">

        <TrendingUp className="w-4 h-4 text-white" />

      </div>



      {/* Spacer */}

      <div className="flex-1" />



      {/* Backend status */}

      <div className="mb-2" title={healthy ? "Backend connected" : healthy === false ? "Backend disconnected" : "Checking..."}>

        {healthy === true && <Wifi className="w-4 h-4 text-emerald-500" />}

        {healthy === false && <WifiOff className="w-4 h-4 text-red-400" />}

        {healthy === null && <Wifi className="w-4 h-4 text-neutral-600 animate-pulse" />}

      </div>

    </aside>

  );

}


