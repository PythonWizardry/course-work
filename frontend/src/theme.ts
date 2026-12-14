import {
  Button,
  createTheme,
  Paper,
  Title,
  type CSSVariablesResolver,
  type MantineColorsTuple,
} from '@mantine/core';

// Colours and tokens come from frontend/DESIGN.md (direction B2). Change them there first.

const brand: MantineColorsTuple = [
  '#F5F9F1', '#EAF3E3', '#D6E9C9', '#BFE0A8', '#A3D184',
  '#84BC62', '#5F9E45', '#3E7D3A', '#2F5A28', '#23441E',
];

const gold: MantineColorsTuple = [
  '#FFF9E3', '#FDF0BE', '#F9E391', '#F3D361', '#EDC945',
  '#E9BF36', '#D0A41F', '#B08512', '#8A6508', '#6F530E',
];

export const theme = createTheme({
  colors: { brand, gold },
  primaryColor: 'brand',
  primaryShade: 7,
  fontFamily: "'Inter Variable', system-ui, sans-serif",
  headings: { fontFamily: "'Inter Variable', system-ui, sans-serif" },
  defaultRadius: 'md',
  radius: { md: '10px', lg: '12px' },
  black: '#1E2A1E',
  other: {
    pageBg: '#DCEDC1',
    sidebarBg: '#23441E',
    sidebarText: '#D9ECCB',
    mutedText: '#5B6B58',
    border: '#D6E9C9',
  },
  components: {
    // Touch target: every button is at least 44 px high.
    Button: Button.extend({ vars: () => ({ root: { '--button-height': '44px' } }) }),
    // Card and table borders. Mantine sets this variable on the Paper element itself, so it is overridden there.
    Paper: Paper.extend({ styles: { root: { '--paper-border-color': '#D6E9C9' } } }),
    Title: Title.extend({ defaultProps: { c: 'brand.9' } }),
  },
});

// Mantine's default "dimmed" grey is only 3.3:1 on white; DESIGN.md's muted text is 5.7:1.
export const cssVariablesResolver: CSSVariablesResolver = () => ({
  variables: {},
  light: { '--mantine-color-dimmed': '#5B6B58' },
  dark: {},
});
