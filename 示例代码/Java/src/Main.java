import java.io.IOException;
import java.util.ArrayList;

public class Main {
    public static void main(String[] args) throws IOException {
        Parser.readInstance();
        if (Parser.jobs.isEmpty()) {
            return;
        }

        GreedyScheduler scheduler = new GreedyScheduler(Parser.servers, Parser.jobs);
        ArrayList<ScheduleRecord> records = scheduler.schedule();
        Output.writeScheduleRecords(records);
    }
}
