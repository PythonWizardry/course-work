import { Container, Paper, Text, Title } from '@mantine/core';
import { Route, Routes } from 'react-router';

// Placeholder until the login page and role-based layout (Phase 9, step 3).
function HomePage() {
  return (
    <Container py="xl">
      <Paper withBorder p="xl" radius="lg">
        <Title order={1}>Student Records</Title>
        <Text c="dimmed">The frontend is running. Login and layout come next.</Text>
      </Paper>
    </Container>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
    </Routes>
  );
}
