// Neumorphic look of the Control Panel. Every shade is a lighter or darker step of
// the page's base colour, chosen separately for each theme.
const themes = {
  light: {
    base: '#ECEDF0',
    // Shadow and highlight around panels, around buttons, and inside recesses.
    'panel-shade': '#CFD0D4', 'panel-light': '#FBFCFE',
    'raised-shade': '#C8C9CE', 'raised-light': '#FCFDFF',
    'sunken-shade': '#C6C7CD', 'sunken-light': '#FBFCFE',
    // Ends of the gradient on raised and pushed-in buttons.
    high: '#F5F6F9', low: '#E3E4E8',
    // Lit edge of a raised surface.
    rim: '#F8F9FB',
    'text-shade': '#A9ABB3', 'text-light': '#FFFFFF',
    focus: '#747A89', selection: '#CBCEDA',
    success: '#007A10', error: '#C80000',
  },
  dark: {
    base: '#18202F',
    'panel-shade': '#0A0E16', 'panel-light': '#263349',
    'raised-shade': '#0B0F18', 'raised-light': '#2B3952',
    'sunken-shade': '#0D121C', 'sunken-light': '#2A374F',
    high: '#202B3F', low: '#161D2B',
    rim: '#2C3A54',
    'text-shade': '#05070B', 'text-light': '#3E5073',
    focus: '#7D90B5', selection: '#3A4B6C',
    success: '#00AF17', error: '#FF6464',
  },
};

function neumorphism({addComponents, matchComponents, theme}) {
  const tokens = (values) => Object.fromEntries(
    Object.entries(values).map(([name, value]) => [`--neu-${name}`, value]));

  // A shadow and its opposite highlight, at a multiple of the surface's depth.
  const pair = (inset, scale, shades) => {
    const length = (factor) => `calc(var(--neu-depth) * ${factor})`;
    return [
      `${inset} ${length(scale)} ${length(scale)} ${length(scale * 2)} var(--neu-${shades}-shade)`,
      `${inset} ${length(-scale)} ${length(-scale)} ${length(scale * 2)} var(--neu-${shades}-light)`,
    ];
  };

  // Every surface lists the same five shadows, so one can ease into another.
  const surface = ({fill = 'none', shades = 'raised', outer = 0, inner = 0}) => ({
    borderRadius: theme('borderRadius.neu'),
    backgroundColor: 'var(--neu-base)',
    backgroundImage: fill,
    boxShadow: [
      ...pair('', outer, shades),
      ...pair('inset', inner, 'sunken'),
      inner ? 'inset 0 0 0 transparent' : 'inset 1px 1px 1px var(--neu-rim)',
    ].join(', '),
  });

  addComponents({
    // Goes on the page's <body>; everything below reads its colours from it.
    '.neu-theme': {
      ...tokens(themes.light),
      '--neu-depth': '6px',
      backgroundColor: 'var(--neu-base)',
      '& ::selection': {backgroundColor: 'var(--neu-selection)'},
    },
    '.dark .neu-theme': tokens(themes.dark),

    '.neu-flat': surface({shades: 'panel', outer: 1}),
    '.neu-convex': surface({fill: 'linear-gradient(145deg, var(--neu-high), var(--neu-low))', outer: 1}),
    '.neu-concave': surface({fill: 'linear-gradient(145deg, var(--neu-low), var(--neu-high))', outer: 0.25, inner: 0.75}),
    '.neu-pressed': surface({inner: 1}),

    // Embosses the text of an element and everything in it. Set on each element,
    // not inherited, so the shadows follow each one's own font size.
    '.neu-text-embossed': {
      '&, & *': {
        '--neu-text-depth': 'clamp(0.6px, 0.045em, 1.75px)',
        textShadow: [
          'var(--neu-text-depth) var(--neu-text-depth) calc(var(--neu-text-depth) * 1.5) var(--neu-text-shade)',
          'calc(var(--neu-text-depth) * -1) calc(var(--neu-text-depth) * -1) var(--neu-text-depth) var(--neu-text-light)',
        ].join(', '),
      },
    },

    // A soft lip around the focused control, in a mid step of the base colour.
    '.neu-focus': {outline: '2px solid var(--neu-focus)', outlineOffset: '2px'},
  });

  // Shadow distance, to suit the size of the element: neu-depth-4, neu-depth-16...
  matchComponents(
    {'neu-depth': (value) => ({'--neu-depth': value})},
    {values: Object.fromEntries([2, 3, 4, 5, 6, 8, 16].map((size) => [size, `${size}px`]))},
  );
}

/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./templates/**/*.html', './static/*.js'],
  darkMode: 'class',
  theme: {
    extend: {
      fontFamily: {inter: ['Inter', 'system-ui', 'sans-serif']},
      colors: {success: 'var(--neu-success)', error: 'var(--neu-error)'},
      borderRadius: {neu: '65px'},
    },
  },
  plugins: [neumorphism],
};
