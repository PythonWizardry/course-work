import { Badge } from '@mantine/core';

/** Login status of a teacher or student; the word is always printed (colour is not the only signal). */
export function ActiveBadge({ isActive }: { isActive: boolean }) {
  return (
    // miw: in a narrow table column Mantine would cut the word to "A…".
    <Badge variant="light" color={isActive ? 'brand' : 'gray'} miw="max-content">
      {isActive ? 'Active' : 'Inactive'}
    </Badge>
  );
}
