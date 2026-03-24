export default {
  plugins: {
    tailwindcss: {},
    autoprefixer: {},
    'postcss-rem-to-pixel': {
      rootValue: 16,
      propList: ['*'],
      replace: true,
      mediaQuery: false,
      minPixelValue: 0
    }
  },
}
