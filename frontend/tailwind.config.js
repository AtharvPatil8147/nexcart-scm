/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        bg: {
          base:  '#F5F7FA',
          card:  '#FFFFFF',
          hover: '#F7F9FC',
        },
        border: '#E4EAF1',
        accent: {
          purple: '#365B85',
          navy:   '#172B4D',
          steel:  '#8BAAC7',
          blue:   '#DCE6F1',
          teal:   '#147D64',
          amber:  '#B54708',
          danger: '#C4320A',
          info:   '#365B85',
        },
        text: {
          primary:   '#1D2939',
          secondary: '#667085',
        },
      },
      fontFamily: {
        sans: [
          'Inter',
          'ui-sans-serif',
          'system-ui',
          '-apple-system',
          'BlinkMacSystemFont',
          'Segoe UI',
          'Roboto',
          'Helvetica Neue',
          'Arial',
          'sans-serif',
        ],
      },
      borderRadius: {
        card: '10px',
      },
      width: {
        sidebar: '240px',
        'sidebar-collapsed': '60px',
      },
      height: {
        topbar: '56px',
      },
    },
  },
  plugins: [],
};
