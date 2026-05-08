/** @type {import('next').NextConfig} */

const nextConfig = {

  reactStrictMode: true,

  // Proxy API calls to FastAPI backend in development

  async rewrites() {

    return [

      {

        source: "/api/health",

        destination: "http://localhost:8001/health",

      },

      {

        source: "/api/:path*",

        destination: "http://localhost:8001/api/:path*",

      },

    ];

  },

};



module.exports = nextConfig;


