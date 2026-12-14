import { createTheme, type MantineColorsTuple } from '@mantine/core';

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
});
