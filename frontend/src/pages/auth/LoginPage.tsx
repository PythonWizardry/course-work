import {
  Alert,
  Button,
  Center,
  Paper,
  PasswordInput,
  Stack,
  Text,
  TextInput,
  Title,
  useMantineTheme,
} from '@mantine/core';
import { isEmail, isNotEmpty, useForm } from '@mantine/form';
import { useMutation } from '@tanstack/react-query';
import { Navigate, useLocation } from 'react-router';

import { getErrorMessage } from '../../api/client.ts';
import { useAuth } from '../../auth/AuthContext.ts';
import { FullPageLoader } from '../../components/FullPageLoader.tsx';
import { homePath } from '../../layout/navigation.ts';

interface LoginValues {
  email: string;
  password: string;
}

export function LoginPage() {
  const { user, isLoading, login } = useAuth();
  const theme = useMantineTheme();
  const location = useLocation();

  const form = useForm<LoginValues>({
    mode: 'uncontrolled',
    initialValues: { email: '', password: '' },
    validate: {
      email: isEmail('Enter a valid email'),
      password: isNotEmpty('Enter your password'),
    },
  });

  const loginMutation = useMutation({
    mutationFn: (values: LoginValues) => login(values.email.trim(), values.password),
  });

  if (isLoading) {
    return <FullPageLoader />;
  }
  // Logged in (just now, or already): go to the page that sent us here, or the role's home.
  if (user !== null) {
    const from = (location.state as { from?: string } | null)?.from;
    return <Navigate to={from ?? homePath(user.role)} replace />;
  }

  return (
    <Center mih="100vh" p="md" bg={theme.other.pageBg}>
      <Paper withBorder p="xl" radius="lg" w="100%" maw={400}>
        <form onSubmit={form.onSubmit((values) => loginMutation.mutate(values))}>
          <Stack>
            <div>
              <Title order={1} fz={28}>
                Student Records
              </Title>
              <Text c="dimmed">Log in with your university email</Text>
            </div>

            {loginMutation.isError && (
              <Alert color="red" title="Login failed">
                {getErrorMessage(loginMutation.error)}
              </Alert>
            )}

            <TextInput
              label="Email"
              type="email"
              autoComplete="username"
              key={form.key('email')}
              {...form.getInputProps('email')}
            />
            <PasswordInput
              label="Password"
              autoComplete="current-password"
              key={form.key('password')}
              {...form.getInputProps('password')}
            />
            <Button type="submit" fullWidth loading={loginMutation.isPending}>
              Log in
            </Button>
          </Stack>
        </form>
      </Paper>
    </Center>
  );
}
