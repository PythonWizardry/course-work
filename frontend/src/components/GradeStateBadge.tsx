import { Badge } from '@mantine/core';

import type { GradeStatus } from '../api/types.ts';

/** Colours from DESIGN.md, "Grade-state badges" (all at least 6.4:1). */
const STATES: Record<GradeStatus, { label: string; bg: string; fg: string }> = {
  NOT_GRADED: { label: 'Not graded', bg: '#EEF1EC', fg: '#4F5A4C' },
  PASSED: { label: 'Passed', bg: '#DFF0D5', fg: '#2A5A1E' },
  DEBT: { label: 'Debt', bg: '#FBE4DE', fg: '#8A2C16' },
  COMMISSION: { label: 'Commission', bg: '#EADCF2', fg: '#5B2A74' },
};

/** The state of a grade; the word is always printed (colour is not the only signal). */
export function GradeStateBadge({ status }: { status: GradeStatus }) {
  const { label, bg, fg } = STATES[status];
  return (
    <Badge bg={bg} c={fg} miw="max-content">
      {label}
    </Badge>
  );
}
