import { BarChart } from '@mantine/charts';
import { Paper, Title } from '@mantine/core';

import type { ReportRow, ReportType } from '../../api/types.ts';

interface Bar {
  name: string;
  value: number;
}

interface ChartConfig {
  title: string;
  toBars: (rows: ReportRow[]) => Bar[];
  /** Scores have a fixed 0-100 axis, so the bars of two reports can be compared. */
  isScore: boolean;
}

/** One bar per row; a row without a value (no grades yet) gets no bar, it stays in the table. */
function barsFrom(rows: ReportRow[], nameColumn: string, valueColumn: string): Bar[] {
  return rows
    .filter((row) => row[valueColumn] !== null)
    .map((row) => ({ name: String(row[nameColumn]), value: Number(row[valueColumn]) }));
}

/** One bar per different value of the column: how many rows have it. */
function countRows(rows: ReportRow[], column: string): Bar[] {
  const counts = new Map<string, number>();
  for (const row of rows) {
    const name = String(row[column]);
    counts.set(name, (counts.get(name) ?? 0) + 1);
  }
  return [...counts].map(([name, value]) => ({ name, value }));
}

const CHARTS: Record<ReportType, ChartConfig> = {
  'group-performance': {
    title: 'Average grade by group',
    toBars: (rows) => barsFrom(rows, 'group', 'average_grade'),
    isScore: true,
  },
  'teacher-statistics': {
    title: 'Average score by teacher',
    toBars: (rows) => barsFrom(rows, 'teacher', 'average_score'),
    isScore: true,
  },
  'academic-debts': {
    title: 'Number of debts by group',
    toBars: (rows) => countRows(rows, 'group'),
    isScore: false,
  },
};

/** A horizontal bar chart of one report (long teacher names stay readable). The table has the same numbers. */
export function ReportChart({ type, rows }: { type: ReportType; rows: ReportRow[] }) {
  const { title, toBars, isScore } = CHARTS[type];
  const bars = toBars(rows);
  if (bars.length === 0) {
    return null;
  }

  return (
    <Paper withBorder radius="lg" p="lg">
      <Title order={2} fz={20} mb="md">
        {title}
      </Title>
      <BarChart
        h={bars.length * 44 + 40}
        data={bars}
        dataKey="name"
        series={[{ name: 'value', label: title, color: 'brand.7' }]}
        orientation="vertical" // Recharts' word for horizontal bars
        gridAxis="none" // every bar has its value printed, so grid lines would add nothing
        textColor="dimmed"
        xAxisProps={{ domain: isScore ? [0, 100] : [0, 'auto'], allowDecimals: false, tickFormatter: String }}
        yAxisProps={{ width: 'auto' }} // as wide as the longest name
        barProps={{ radius: [0, 4, 4, 0] }}
        maxBarWidth={24}
        valueFormatter={(value) => (isScore ? value.toFixed(2) : String(value))}
        withBarValueLabel
        valueLabelProps={{ position: 'right' }}
      />
    </Paper>
  );
}
