
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),

    VitePWA({
      registerType: 'autoUpdate',

      includeAssets: ['accessibility-icon.svg'],

      manifest: {
        name: 'Digital Accessibility Evaluator',
        short_name: 'Accessibility Evaluator',
        description: 'Evaluate websites for WCAG accessibility issues and get improvement recommendations.',

        theme_color: '#0b1120',
        background_color: '#0b1120',

        display: 'standalone',
        orientation: 'any',

        start_url: '/',
        scope: '/',

        icons: [
          {
            src: '/accessibility-icon.svg',
            sizes: 'any',
            type: 'image/svg+xml',
            purpose: 'any'
          }
        ]
      },

      workbox: {
        globPatterns: [
          '**/*.{js,css,html,svg,png,ico,woff2}'
        ]
      }
    })
  ],
})
