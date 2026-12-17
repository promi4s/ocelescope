import { Container, Stack } from "@mantine/core";
import { defineModuleRoute } from "@ocelescope/core";
import ArtifactTable from "../components/ArtifactTable";

const ResourceManagementPage: React.FC<{ children?: React.ReactNode }> = ({
  children,
}) => {
  return (
    <Container h="100%" p="md">
      <Stack gap={"sm"} h="100%">
        <ArtifactTable />
        {children}
      </Stack>
    </Container>
  );
};

export default defineModuleRoute({
  component: ResourceManagementPage,
  label: "Management",
  name: "management",
});
