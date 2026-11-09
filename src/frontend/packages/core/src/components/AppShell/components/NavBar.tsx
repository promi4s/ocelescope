import {
  AppShell,
  Button,
  Divider,
  Group,
  Modal,
  NavLink,
  Stack,
  Text,
  UnstyledButton,
} from "@mantine/core";
import { useLogout } from "@ocelescope/api-base";
import { useQueryClient } from "@tanstack/react-query";
import { LogOutIcon, PackageIcon } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/router";
import { Fragment, useMemo, useState } from "react";
import { OCEL_FORMAT, useCurrentLog } from "../../../hooks/useCurrentLog";
import useModulePath from "../../../hooks/useModulePath";
import type {
  ModuleDefinition,
  ModuleRouteDefinition,
  OcelescopeConfig,
} from "../../../lib/config";
import { getModuleRoute } from "../../../lib/getModuleRoute";
import type { CurrentLog } from "../../../store/currentOcelStore";
import classes from "../AppShell.module.css";

const LogoutButton: React.FC = () => {
  const [isModalOpen, setIsModalOpen] = useState(false);
  const queryClient = useQueryClient();
  const { push } = useRouter();
  const { mutate: logout } = useLogout({
    mutation: {
      onSuccess: () => {
        queryClient.clear();
        setIsModalOpen(false);
        push("/");
      },
    },
  });

  return (
    <>
      <Modal
        opened={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Are you sure?"
      >
        <Text>
          If you leave now, all your data and progress will be{" "}
          <strong>deleted permanently</strong>. This action cannot be undone.
        </Text>

        <Button
          color="red"
          mt="md"
          onClick={() => {
            logout();
          }}
          fullWidth
        >
          Accept
        </Button>
      </Modal>
      <UnstyledButton
        className={classes.button ?? ""}
        onClick={() => setIsModalOpen(true)}
      >
        <Group justify={"space-between"} w={"100%"}>
          <Text style={{ lineHeight: 1 }}>Reset Session</Text>
          <LogOutIcon className={classes.buttonIcon} />
        </Group>
      </UnstyledButton>
    </>
  );
};

const isRouteEnabled = (
  { requiresOcel, requiresLog }: ModuleRouteDefinition,
  currentLog: CurrentLog | null,
) => {
  if (requiresLog) {
    return !!currentLog && requiresLog.includes(currentLog.format);
  }
  if (requiresOcel) {
    return currentLog?.format === OCEL_FORMAT;
  }
  return true;
};

const NavbarGroup = ({
  modules,
  modulePath,
  currentLog,
}: {
  modules: ModuleDefinition[];
  currentLog: CurrentLog | null;
  modulePath?: {
    moduleName?: string;
    routeName?: string;
  };
}) => {
  return modules.map(({ label, name, icon: Icon = PackageIcon, routes }) => {
    const isModuleDisabled = !Object.values(routes).some((route) =>
      isRouteEnabled(route, currentLog),
    );

    return (
      <NavLink
        key={name}
        leftSection={<Icon width={18} height={18} size={18} />}
        label={label}
        defaultOpened={name === modulePath?.moduleName}
        component={Link}
        href={getModuleRoute({
          moduleName: name,
        })}
        disabled={isModuleDisabled}
        {...(isModuleDisabled ? { opened: false } : {})}
        active={
          Object.keys(routes).length === 1 && name === modulePath?.moduleName
        }
      >
        {Object.keys(routes).length > 1 &&
          Object.values(routes).map((route) => (
            <NavLink
              key={route.name}
              label={route.label}
              href={getModuleRoute({
                moduleName: name,
                routeName: route.name,
              })}
              disabled={!isRouteEnabled(route, currentLog)}
              component={Link}
              active={
                name === modulePath?.moduleName &&
                route.name === modulePath.routeName
              }
            />
          ))}
      </NavLink>
    );
  });
};

const NavBar: React.FC<{ config: OcelescopeConfig }> = ({ config }) => {
  const { modules = [], navbarGroups } = config;

  const modulePath = useModulePath(config);
  const { log: currentLog } = useCurrentLog();

  const moduleGroups = useMemo(() => {
    if (!navbarGroups) {
      return [{ title: undefined, modules: modules as ModuleDefinition[] }];
    }

    const groupedModuleNames = navbarGroups.flatMap(
      ({ modulesNames }) => modulesNames,
    );

    const ungroupedModules = modules.filter(
      ({ name }) => !groupedModuleNames.includes(name),
    );

    return [
      ...navbarGroups.map(({ modulesNames, title }) => ({
        title,
        modules: modulesNames
          .map((moduleName) => modules.find(({ name }) => name === moduleName))
          .filter((module) => !!module),
      })),
      ...(ungroupedModules.length > 0
        ? [
            {
              title: undefined,
              modules: ungroupedModules,
            },
          ]
        : []),
    ];
  }, [modules, navbarGroups]);

  return (
    <AppShell.Navbar className={classes.navbar ?? ""}>
      <Stack justify="space-between" h={"100%"} gap={0}>
        <Stack gap={0} flex={1}>
          {moduleGroups.map(({ modules, title }, index) => (
            <Fragment key={index}>
              {index > 0 && (
                <Divider label={title} my={!title ? 9 : undefined} />
              )}
              <NavbarGroup
                modules={modules}
                currentLog={currentLog}
                modulePath={modulePath}
              />
            </Fragment>
          ))}
        </Stack>
        <Divider />
        <LogoutButton />
      </Stack>
    </AppShell.Navbar>
  );
};

export default NavBar;
