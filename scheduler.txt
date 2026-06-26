# computer science 305 - assignment 3: development of real-time scheduling simulator
# name: Amr Osman
# date:  2026-06-25
# --------------------------
# resources used: 
# I used https://chatgpt.com/share/6a3d991d-6868-83ea-91b4-44236edb13d6
# to find the resources and plan the implementation, but all code is my own.
# and AI was not used to write any part ofthe code.
# operating sysem concepts : https://www.amazon.com/Operating-System-Concepts-Abraham-Silberschatz/dp/1119800366/ref=sr_1_1?crid=1SSK1G6H4IEDX&dib=eyJ2IjoiMSJ9.Z5vIO15Bepq9Uxbz_5C2droOiyvrjW2g9NRm-npfy7h0xQrFULKRAe09-zW9EmR6Mf65abr5JL2GWkoaDfn-IFGC37QBtPnEMhGTvetIUcC4rdIS1o12EfofmJo2t0OEu_tuxuBZElC11BfFlmHxmHfC3AbpFetfO38mttyyOGk-Y4Y3dJMVree-3YpVr5AW0_XSupLv3GNlgyE2VoTEcAgYhZ4tjL3QX6SL-R11e88.-JDWcc0aqibJ6QjiXfrnGXDsEQTPlX7yybtLj6C71r4&dib_tag=se&keywords=operating+system+concepts&qid=1782423844&sprefix=operating+syste%2Caps%2C155&sr=8-1
# 3 different scheduling algs [ rm, dm, edf] https://study.com/academy/lesson/deadline-scheduling-for-real-time-systems.html
# Deadline Monotonic Scheduling  https://www.geeksforgeeks.org/operating-systems/deadline-monotonic-cpu-scheduling/
# Rate monotonic  https://www.geeksforgeeks.org/operating-systems/rate-monotonic-scheduling/
# Earliest Deadline First (EDF) https://www.geeksforgeeks.org/operating-systems/earliest-deadline-first-edf-cpu-scheduling-algorithm/
# ----------------------------------------------

# reads input file 
def read_input_file(filename):

    # open file
    # TODO: handle not found
    f = open(filename, "r")
    lines = f.readlines()
    f.close()

    # first line has num of procs and overhead
    line_0 = lines[0].strip().split()
    number_of_processes = int(line_0[0])
    process_switch_overhead = int(line_0[1])

    #  process data
    process_data = []

    for i in range(1, len(lines)):
        line = lines[i].strip()
        if line == "" or line.startswith("#"):
            continue  # skip empty lines
        parts = line.split()
        proc_num = int(parts[0])
        arrival = int(parts[1])
        deadline = int(parts[2])
        period = int(parts[3])
        service_time = (proc_num% number_of_processes) + 1 # assign service_time based on proc_num
        #print(f"Process {proc_num} has service time {service_time}")
        process_data.append([proc_num, arrival, deadline, period, service_time])
    

    return number_of_processes, process_switch_overhead, process_data


# run the schedule
def run(processes, overhead, policy, max_time):

    n = len(processes)

    # next_release, job num, completed times, missed deadlines
    next_release_time = []
    job_number = []
    completed_jobs = []
    missed_deadlines = []

    for i in range(n):
        next_release_time.append(0)
        job_number.append(0)
        completed_jobs.append([])
        missed_deadlines.append([])

    # ready queue holds jobs that can run
    # [priority, proc_idx, job_num, abs_deadline, remaining]
    # lower priority num = higher priority
    ready_queue = []

    running = None      # currently running job (or none)
    finished_jobs = set()         # finished jobs by (proc_idx, job_num)
    deadline_events = []          # upcoming deadline checks [time, proc_idx, job_num]

    current_time = 0
    schedule_feasible = True
    first_miss_time = -1
    first_miss_process = -1
    total_cpu_time = 0
    just_switched = False  # context switch

    # main loop
    while current_time < max_time and schedule_feasible == True:

        # earliest next process arrival
        next_arrival_time = max_time + 1  
        for p in range(n):
            if next_release_time[p] < next_arrival_time and next_release_time[p] < max_time:
                next_arrival_time = next_release_time[p]

        # when current job finishes use now + remaining service
        if running is not None:
            completion_time = current_time + running[4]
        else:
            completion_time = max_time + 1

        # earliest next deadline
        next_deadline_time = max_time + 1
        for d in range(len(deadline_events)):
            if deadline_events[d][0] < next_deadline_time:
                next_deadline_time = deadline_events[d][0]

        # check if nothing left to do
        if next_arrival_time > max_time and running is None and len(ready_queue) == 0 and len(deadline_events) == 0:
            break

        # check which event is first
        # completion checked before deadline so on-time finish count
        next_event_time = min(next_arrival_time, completion_time, next_deadline_time)

        if next_event_time > max_time:
            if running is not None or len(ready_queue) > 0:
                next_event_time = max_time
            else:
                break

        # advance time
        time_passed = next_event_time - current_time
        if running is not None:
            running[4] = running[4] - time_passed  # decr remaining
            total_cpu_time = total_cpu_time + time_passed

        current_time = next_event_time

        # add context switch overhead
        # it is 0, but  added for consistency
        if overhead > 0 and just_switched:
            current_time = current_time + overhead
            total_cpu_time = total_cpu_time + overhead
            just_switched = False

        # job completion 
        if running is not None and running[4] <= 0:
            finished_jobs.add((running[1], running[2]))
            completed_jobs[running[1]].append(current_time)
            running = None
            if len(ready_queue) > 0:
                ready_queue.sort(key=lambda x: x[0])
                next_job = ready_queue.pop(0)
                running = [next_job[0], next_job[1], next_job[2], next_job[3], next_job[4]]
                just_switched = True

        # process arrivals 
        for p in range(n):
            if next_release_time[p] == current_time and current_time < max_time:
                job_number[p] = job_number[p] + 1
                job_num = job_number[p]

                relative_deadline = processes[p][2]
                abs_deadline = current_time + relative_deadline

                if policy == "RM":
                    priority_value = processes[p][3]  # period
                elif policy == "DM":
                    priority_value = processes[p][2]  # relative deadline
                elif policy == "EDF":
                    priority_value = abs_deadline
                else:
                    priority_value = 0

                service_val = processes[p][4]
                ready_queue.append([priority_value, p, job_num, abs_deadline, service_val])
                deadline_events.append([abs_deadline, p, job_num])
                next_release_time[p] = current_time + processes[p][3]

        #preemption check
        if running is not None and len(ready_queue) > 0:
            ready_queue.sort(key=lambda x: x[0])
            if ready_queue[0][0] < running[0]:
                ready_queue.append(running)
                ready_queue.sort(key=lambda x: x[0])
                next_job = ready_queue.pop(0)
                running = [next_job[0], next_job[1], next_job[2], next_job[3], next_job[4]]
                just_switched = True

        #  deadline check
        i = 0
        while i < len(deadline_events):
            if deadline_events[i][0] == current_time:
                de_pid = deadline_events[i][1]
                de_job = deadline_events[i][2]
                if (de_pid, de_job) not in finished_jobs:
                    if schedule_feasible == True:
                        schedule_feasible = False
                        first_miss_time = current_time
                        first_miss_process = processes[de_pid][0]
                    missed_deadlines[de_pid].append(current_time)
                deadline_events.pop(i)
            else:
                i = i + 1

        # start idle cpu if jobs waiting 
        if running is None and len(ready_queue) > 0:
            ready_queue.sort(key=lambda x: x[0])
            next_job = ready_queue.pop(0)
            running = [next_job[0], next_job[1], next_job[2], next_job[3], next_job[4]]

        if schedule_feasible == False:
            break

    if current_time > 0:
        cpu_utilization = total_cpu_time / current_time
    else:
        cpu_utilization = 0.0

    return {
        "feasible": schedule_feasible,
        "first_miss_time": first_miss_time,
        "first_miss_process": first_miss_process,
        "completed_jobs": completed_jobs,
        "missed_deadlines": missed_deadlines,
        "cpu_utilization": cpu_utilization,
        "total_cpu_time": total_cpu_time,
        "simulation_time": current_time,
        "max_time": max_time
    }



# write result to output.txt
def write_output_file(results, processes, filename):

    f = open(filename, "w")

    f.write("Realtime schedule simulator result\n")
    f.write("===============================\n")
    f.write("course: CS-305 - assignment 3\n")
    f.write("\n")

    policies = ["DM", "RM", "EDF"]

    for policy in policies:
        r = results[policy]

        f.write(policy + " Results:\n")
        f.write("-----------\n")

        if r["feasible"] == True:
            f.write("Schedule is feasible across the full " + str(r["max_time"]) + "-unit window.\n")
            f.write("No deadlines were missed during the simulation period.\n")
        else:
            f.write("Schedule feasible from 0 to " + str(r["first_miss_time"]) + " units. ")
            f.write("At " + str(r["first_miss_time"]) + ", process " + str(r["first_miss_process"]) + " did not meet deadline.\n")

        f.write("CPU time took " + str(int(r["total_cpu_time"])) + " units. ")
        f.write("CPU utilization: " + str(round(r["cpu_utilization"] * 100, 2)) + "%\n")

        for i in range(len(processes)):
            pid = processes[i][0]
            arrival = processes[i][1]
            dl = processes[i][2]
            period = processes[i][3]
            service = processes[i][4]

            finish_times = r["completed_jobs"][i]
            finish_str = ""
            for j in range(len(finish_times)):
                if j > 0:
                    finish_str = finish_str + ", "
                finish_str = finish_str + str(finish_times[j])
            if finish_str == "":
                finish_str = "N/A"

            f.write("Process " + str(pid) + ": ")
            f.write("Arrival Time: " + str(arrival) + ", ")
            f.write("Service: " + str(service) + ", ")
            f.write("Deadline: " + str(dl) + ", ")
            f.write("Period: " + str(period) + ", ")
            f.write("finish: " + finish_str + ".\n")

        f.write("\n")

    f.close()



def main():

    input_filename = "input.txt"
    print("reading input file: " + input_filename)
    num_proc, overhead, processes = read_input_file(input_filename)

    print("overhead: " + str(overhead))
    print("number of processes: " + str(num_proc))
    print("===================================")

    results = {}

    print("### running DM simulation")
    results["DM"] = run(processes,  overhead, "DM", 413)

    print("### running RM simulation")
    results["RM"] = run(processes,  overhead, "RM", 101)

    print("### running EDF simulation")
    results["EDF"] = run(processes,  overhead, "EDF", 500)

    output_filename = "output.txt"
    print("==================================")
    print("saving results to " + output_filename)
    write_output_file(results, processes, output_filename)

    print("Done!, see " + output_filename + " for result")



if __name__ == "__main__":
    main()