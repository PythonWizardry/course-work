import { Paper, Text, Title } from '@mantine/core';

/** Stands in for a page that a later phase of docs/PLAN.md builds. */
export function PlaceholderPage({ title, phase }: { title: string; phase: number }) {
  return (
    <Paper withBorder p="xl" radius="lg">
      <Title order={2}>{title}</Title>
      <Text c="dimmed">This page comes in Phase {phase}.</Text>
    </Paper>
  );
}
