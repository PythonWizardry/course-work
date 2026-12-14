import { Alert, Button, Group, Modal, Text } from '@mantine/core';

import { getErrorMessage } from '../api/client.ts';

interface DeleteConfirmModalProps {
  /** What is deleted, e.g. `group "KN-21"`. */
  itemName: string;
  onConfirm: () => void;
  onClose: () => void;
  isDeleting: boolean;
  /** The failed delete, e.g. the backend's 409 "has related data". */
  error: unknown;
}

/** "Are you sure?" dialog shared by the admin pages; render it only while it is open. */
export function DeleteConfirmModal({ itemName, onConfirm, onClose, isDeleting, error }: DeleteConfirmModalProps) {
  return (
    <Modal opened onClose={onClose} title="Confirm deletion" centered>
      <Text mb="md">Delete {itemName}? This cannot be undone.</Text>
      {error !== null && (
        <Alert color="red" mb="md" title="Not deleted">
          {getErrorMessage(error)}
        </Alert>
      )}
      <Group justify="flex-end">
        <Button variant="outline" onClick={onClose}>
          Cancel
        </Button>
        {/* red.9: white text on it is 5.8:1 (Mantine's default red is below 4.5:1) */}
        <Button color="red.9" onClick={onConfirm} loading={isDeleting}>
          Delete
        </Button>
      </Group>
    </Modal>
  );
}
