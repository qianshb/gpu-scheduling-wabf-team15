import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;

class RecordByJobIdComparator implements Comparator<ScheduleRecord> {
    public int compare(ScheduleRecord a, ScheduleRecord b) {
        return Integer.compare(a.jobId, b.jobId);
    }
}

class Output {
    static void writeScheduleRecords(ArrayList<ScheduleRecord> records) {
        Collections.sort(records, new RecordByJobIdComparator());

        StringBuilder out = new StringBuilder();
        for (int i = 0; i < records.size(); ++i) {
            ScheduleRecord record = records.get(i);
            out.append(record.jobId).append(' ')
               .append(record.serverId).append(' ')
               .append(record.startTime).append(' ')
               .append(record.gpuUsed).append(' ')
               .append(record.finishTime).append('\n');
        }
        System.out.print(out.toString());
    }
}
