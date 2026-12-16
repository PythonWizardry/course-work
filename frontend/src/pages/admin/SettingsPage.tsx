import { Alert, Button, Group, Loader, NumberInput, Paper, Radio, Stack, Title } from '@mantine/core';
import { isInRange, useForm } from '@mantine/form';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { getErrorMessage } from '../../api/client.ts';
import { getSettings, updateSettings } from '../../api/settings.ts';
import type { AverageStrategy, SystemSettings } from '../../api/types.ts';

/** One option per Strategy class in backend/app/domain/average_strategies.py. */
const STRATEGIES: { value: AverageStrategy; label: string; description: string }[] = [
  {
    value: 'credit_weighted',
    label: 'Weighted by credits',
    description: 'A subject with more ECTS credits counts more.',
  },
  { value: 'simple', label: 'Simple', description: 'Every grade counts equally.' },
  {
    value: 'semester',
    label: 'Latest semester',
    description: "Simple average of the student's latest semester with grades.",
  },
];

export function SettingsPage() {
  const settingsQuery = useQuery({ queryKey: ['settings'], queryFn: getSettings });

  return (
    <>
      <Title order={1} fz={28} mb="lg">
        Settings
      </Title>
      {settingsQuery.isPending && <Loader />}
      {settingsQuery.isError && (
        <Alert color="red" title="Could not load the settings">
          {getErrorMessage(settingsQuery.error)}
        </Alert>
      )}
      {settingsQuery.data && <SettingsForm settings={settingsQuery.data} />}
    </>
  );
}

/** Rendered only after the settings are loaded, because the form takes its initial values once. */
function SettingsForm({ settings }: { settings: SystemSettings }) {
  const queryClient = useQueryClient();

  const saveMutation = useMutation({
    mutationFn: (values: SystemSettings) => updateSettings(values),
    onSuccess: (saved) => queryClient.setQueryData(['settings'], saved),
  });

  const form = useForm<SystemSettings>({
    mode: 'uncontrolled',
    initialValues: settings,
    // The backend's limits (schemas/settings.py).
    validate: { pass_threshold: isInRange({ min: 1, max: 100 }, 'From 1 to 100') },
    onValuesChange: () => saveMutation.reset(), // "Saved" is about the old values
  });

  return (
    <Paper withBorder radius="lg" p="lg" maw={640}>
      <form onSubmit={form.onSubmit((values) => saveMutation.mutate(values))}>
        <Stack gap="lg">
          <NumberInput
            label="Pass threshold"
            description="The lowest score that passes. A new value applies to grades recorded from now on; grades already recorded keep their state."
            min={1}
            max={100}
            allowDecimal={false}
            clampBehavior="none" // 500 shows an error instead of silently becoming 100
            key={form.key('pass_threshold')}
            {...form.getInputProps('pass_threshold')}
          />
          <Radio.Group
            label="Average grade formula"
            description="Saving recalculates the average of every student."
            key={form.key('average_strategy')}
            {...form.getInputProps('average_strategy')}
          >
            <Stack gap="sm" mt="sm">
              {STRATEGIES.map(({ value, label, description }) => (
                <Radio key={value} value={value} label={label} description={description} />
              ))}
            </Stack>
          </Radio.Group>

          {saveMutation.isError && (
            <Alert color="red" title="Not saved">
              {getErrorMessage(saveMutation.error)}
            </Alert>
          )}
          {saveMutation.isSuccess && <Alert color="brand">Saved. Averages are recalculated.</Alert>}

          <Group justify="flex-end">
            <Button type="submit" loading={saveMutation.isPending}>
              Save
            </Button>
          </Group>
        </Stack>
      </form>
    </Paper>
  );
}
