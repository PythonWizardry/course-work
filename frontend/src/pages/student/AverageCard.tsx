import { Paper, Text } from '@mantine/core';

/** The gold average card (DESIGN.md, "Gold rules"). Shows the value stored by the backend, never calculates it. */
export function AverageCard({ average }: { average: number | null }) {
  return (
    <Paper withBorder radius="lg" p="lg" bg="gold.0" style={{ borderColor: 'var(--mantine-color-gold-3)' }}>
      <Text c="dimmed">Average grade</Text>
      <Text fz={40} fw={700} lh={1.2} c="gold.9">
        {average === null ? '—' : average.toFixed(2)}
      </Text>
      {average === null && <Text size="sm">No graded subjects yet</Text>}
    </Paper>
  );
}
