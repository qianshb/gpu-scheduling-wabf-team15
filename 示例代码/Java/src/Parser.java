import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.util.ArrayList;

class Parser {
    static ArrayList<ServerSpec> servers;
    static ArrayList<Job> jobs;

    static void readInstance() throws IOException {
        BufferedReader reader = new BufferedReader(new InputStreamReader(System.in));
        StringBuilder sb = new StringBuilder();
        String line;
        while ((line = reader.readLine()) != null) {
            sb.append(line).append(' ');
        }
        reader.close();

        String[] tokens = sb.toString().trim().split("\\s+");
        if (tokens.length < 2 || tokens[0].isEmpty()) {
            servers = new ArrayList<ServerSpec>();
            jobs = new ArrayList<Job>();
            return;
        }

        int cursor = 0;
        int serverCount = Integer.parseInt(tokens[cursor]);
        int jobCount = Integer.parseInt(tokens[cursor + 1]);
        cursor += 2;

        servers = new ArrayList<ServerSpec>();
        for (int serverId = 1; serverId <= serverCount; ++serverId) {
            int gpuCount = Integer.parseInt(tokens[cursor]);
            int gpuMemory = Integer.parseInt(tokens[cursor + 1]);
            int cpuCores = Integer.parseInt(tokens[cursor + 2]);
            int memory = Integer.parseInt(tokens[cursor + 3]);
            cursor += 4;
            servers.add(new ServerSpec(serverId, gpuCount, gpuMemory, cpuCores, memory));
        }

        jobs = new ArrayList<Job>();
        for (int jobId = 1; jobId <= jobCount; ++jobId) {
            int releaseTime = Integer.parseInt(tokens[cursor]);
            int duration = Integer.parseInt(tokens[cursor + 1]);
            int minGpu = Integer.parseInt(tokens[cursor + 2]);
            int gpuMemory = Integer.parseInt(tokens[cursor + 3]);
            int cpuCores = Integer.parseInt(tokens[cursor + 4]);
            int memory = Integer.parseInt(tokens[cursor + 5]);
            int weight = Integer.parseInt(tokens[cursor + 6]);
            cursor += 7;
            jobs.add(new Job(jobId, releaseTime, duration, minGpu, gpuMemory, cpuCores, memory, weight));
        }
    }
}
