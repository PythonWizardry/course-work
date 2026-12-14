import { Paper, Table, Text, UnstyledButton } from '@mantine/core';

import type { ScheduleSlot } from '../api/types.ts';
import classes from './ScheduleGrid.module.css';
import { DAY_NAMES, PAIR_NUMBERS } from './week.ts';

interface ScheduleGridProps {
  slots: ScheduleSlot[];
  /** What the second line of a class shows: the teacher (a group's week) or the group (a teacher's week). */
  secondLine: 'teacher' | 'group';
  /** Given = the classes are clickable (admin edit); left out = read-only timetable. */
  onSlotClick?: (slot: ScheduleSlot) => void;
  /** Given = empty cells get an "add" button. */
  onEmptyClick?: (day: number, pair: number) => void;
}

/** A week as a table: pairs 1-8 as rows, Monday-Saturday as columns. */
export function ScheduleGrid({ slots, secondLine, onSlotClick, onEmptyClick }: ScheduleGridProps) {
  // At most one class per cell: the backend forbids two classes of a group (or a teacher) at once.
  const byCell = new Map(slots.map((slot) => [`${slot.day_of_week}-${slot.pair_number}`, slot]));

  function renderCell(day: number, pair: number) {
    const slot = byCell.get(`${day}-${pair}`);
    const where = `${DAY_NAMES[day - 1]}, pair ${pair}`;
    if (slot) {
      const content = (
        <>
          <Text size="sm" fw={600} lineClamp={2}>
            {slot.subject_name}
          </Text>
          <Text size="sm" c="dimmed" lineClamp={2}>
            {secondLine === 'teacher' ? slot.teacher_name : slot.group_name}
          </Text>
          <Text size="sm" c="dimmed">
            Room {slot.room}
          </Text>
        </>
      );
      return onSlotClick ? (
        <UnstyledButton className={classes.slot} onClick={() => onSlotClick(slot)} aria-label={`Edit ${slot.subject_name}, ${where}`}>
          {content}
        </UnstyledButton>
      ) : (
        <div className={classes.slot}>{content}</div>
      );
    }
    if (onEmptyClick) {
      return (
        <UnstyledButton className={classes.addButton} onClick={() => onEmptyClick(day, pair)} aria-label={`Add class, ${where}`}>
          <Text ta="center" size="xl">
            +
          </Text>
        </UnstyledButton>
      );
    }
    return null;
  }

  return (
    <Paper withBorder radius="lg">
      {/* 900: fits the card on a 1280 px screen; smaller screens scroll sideways. */}
      <Table.ScrollContainer type="native" minWidth={900}>
        <Table className={classes.table} verticalSpacing={6} horizontalSpacing={6} withColumnBorders>
          <Table.Thead>
            <Table.Tr>
              <Table.Th className={classes.pairCell}>Pair</Table.Th>
              {DAY_NAMES.map((day) => (
                <Table.Th key={day}>{day}</Table.Th>
              ))}
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {PAIR_NUMBERS.map((pair) => (
              <Table.Tr key={pair}>
                <Table.Td className={classes.pairCell} fw={600}>
                  {pair}
                </Table.Td>
                {DAY_NAMES.map((_, index) => (
                  <Table.Td key={index}>{renderCell(index + 1, pair)}</Table.Td>
                ))}
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </Table.ScrollContainer>
    </Paper>
  );
}
