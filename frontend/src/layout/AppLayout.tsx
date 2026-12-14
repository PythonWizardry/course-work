import { AppShell, Burger, Button, Group, NavLink, Text, useMantineTheme } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { Link, Outlet, useLocation } from 'react-router';

import { useAuth } from '../auth/AuthContext.ts';
import classes from './AppLayout.module.css';
import { NAV_ITEMS } from './navigation.ts';

/** Frame of every page after login: sidebar with the user's menu, header, page content. */
export function AppLayout() {
  const { user, logout } = useAuth();
  const theme = useMantineTheme();
  const { pathname } = useLocation();
  const [menuOpened, { toggle: toggleMenu, close: closeMenu }] = useDisclosure();

  if (user === null) {
    return null; // RequireAuth renders this layout only for a logged-in user
  }
  const items = NAV_ITEMS[user.role];
  const current = items.find((item) => pathname.startsWith(item.path));

  return (
    <AppShell
      layout="alt"
      header={{ height: 64 }}
      navbar={{ width: 240, breakpoint: 'sm', collapsed: { mobile: !menuOpened } }}
      padding={32}
      withBorder={false}
    >
      <AppShell.Header className={classes.header}>
        <Group h="100%" px="md" justify="space-between" wrap="nowrap">
          <Group gap="sm" wrap="nowrap">
            <Burger
              opened={menuOpened}
              onClick={toggleMenu}
              hiddenFrom="sm"
              size="sm"
              aria-label="Toggle menu"
            />
            <Text fw={600}>{current?.label}</Text>
          </Group>
          <Group gap="sm" wrap="nowrap">
            <Text size="sm" c="dimmed" visibleFrom="xs">
              {user.email}
            </Text>
            <Button variant="outline" onClick={logout}>
              Log out
            </Button>
          </Group>
        </Group>
      </AppShell.Header>

      <AppShell.Navbar p="md" bg={theme.other.sidebarBg}>
        <Group justify="space-between" mb="lg" wrap="nowrap">
          <Text fz={20} fw={700} className={classes.appName}>
            Student Records
          </Text>
          <Burger
            opened={menuOpened}
            onClick={toggleMenu}
            hiddenFrom="sm"
            size="sm"
            color={theme.other.sidebarText}
            aria-label="Close menu"
          />
        </Group>
        {items.map((item) => (
          <NavLink
            key={item.path}
            component={Link}
            to={item.path}
            label={item.label}
            active={item === current}
            onClick={closeMenu}
            className={classes.link}
          />
        ))}
      </AppShell.Navbar>

      <AppShell.Main bg={theme.other.pageBg}>
        <Outlet />
      </AppShell.Main>
    </AppShell>
  );
}
