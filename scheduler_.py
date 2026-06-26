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


# =============================================================================
# FUNCTION 1: read the input file and turn its text into Python data
# =============================================================================
# A "function" is a named, reusable block of code. This one takes a filename
# (a string like "input.txt") and gives back the numbers/rows we read from it.
def read_input_file(filename):

    # open the file in "r" mode, which means "read" (we only look, never change it).
    # open() returns a "file object" that we store in the variable f.
    # TODO: handle not found
    f = open(filename, "r")
    # read EVERY line of the file at once into a Python list called lines.
    # Each element of the list is one line of text (including its newline "\n").
    lines = f.readlines()
    # close the file. Once we have the text in memory we don't need the file open,
    # and closing frees up the operating system resource.
    f.close()

    # first line has num of procs and overhead
    # lines[0] is the first line. .strip() removes spaces/newlines from the ends.
    # .split() breaks the text on spaces into a list of pieces, e.g. "5 0" -> ["5", "0"].
    line_0 = lines[0].strip().split()
    # the first piece is the process count. int(...) converts the text "5" into the number 5.
    number_of_processes = int(line_0[0])
    # the second piece is the context-switch overhead, also converted to a number.
    process_switch_overhead = int(line_0[1])

    #  process data
    # make an empty list. We will fill it with one row per process as we read them.
    process_data = []

    # loop over the remaining lines. range(1, len(lines)) gives the index numbers
    # 1, 2, 3, ... up to the last line. We start at 1 to SKIP line 0 (already handled).
    for i in range(1, len(lines)):
        # grab line number i and trim the whitespace off the ends.
        line = lines[i].strip()
        # if the line is empty, OR it begins with "#" (a comment), skip it and
        # move on to the next loop iteration. "continue" jumps to the next i.
        if line == "" or line.startswith("#"):
            continue  # skip empty lines
        # split this line on spaces into its individual fields/columns.
        parts = line.split()
        # the columns are: process number, arrival time, deadline, period.
        # int(...) converts each text field into an actual integer.
        proc_num = int(parts[0])      # the process's ID number
        arrival = int(parts[1])       # when the process first shows up
        deadline = int(parts[2])      # relative deadline (time allowed after arrival)
        period = int(parts[3])        # how often the process repeats
        # service_time = how long the job needs the CPU.
        # The "%" is the modulo (remainder) operator: proc_num % number_of_processes
        # gives the remainder of dividing proc_num by the process count, then we add 1.
        # This is the assignment's rule for deriving service time from the ID.
        service_time = (proc_num% number_of_processes) + 1 # assign service_time based on proc_num
        #print(f"Process {proc_num} has service time {service_time}")
        # bundle the five values into a small list (a "row") and add it to process_data.
        # .append(...) adds one item to the end of a list.
        process_data.append([proc_num, arrival, deadline, period, service_time])
    

    # hand back three things to whoever called this function:
    # the process count, the overhead, and the full table of process rows.
    return number_of_processes, process_switch_overhead, process_data


# =============================================================================
# FUNCTION 2: run the actual simulation for one scheduling policy
# =============================================================================
# processes = the table from read_input_file
# overhead  = context-switch cost
# policy    = which algorithm: "RM", "DM", or "EDF"
# max_time  = how many time units to simulate before stopping
def run(processes, overhead, policy, max_time):

    # n = the number of processes. len(...) counts how many rows are in the table.
    n = len(processes)

    # next_release, job num, completed times, missed deadlines
    # We create four parallel lists, one slot per process (index 0..n-1).
    next_release_time = []   # the next time each process will release a new job
    job_number = []          # how many jobs each process has released so far
    completed_jobs = []      # list of finish times for each process
    missed_deadlines = []    # list of times each process missed a deadline

    # loop n times to give every process its own starting slot in each list above.
    for i in range(n):
        next_release_time.append(0)   # everyone's first job is released at time 0
        job_number.append(0)          # nobody has released any jobs yet
        completed_jobs.append([])     # empty list of completions (filled later)
        missed_deadlines.append([])   # empty list of misses (filled later)

    # ready queue holds jobs that can run
    # [priority, proc_idx, job_num, abs_deadline, remaining]
    # lower priority num = higher priority
    # The ready queue is the waiting room: jobs that have arrived but aren't running yet.
    ready_queue = []

    running = None      # currently running job (or none) -> None means CPU is idle
    finished_jobs = set()         # finished jobs by (proc_idx, job_num)
    # a "set" is like a list but only stores unique items and is fast to search.
    # We use it to quickly ask "did this exact job finish already?".
    deadline_events = []          # upcoming deadline checks [time, proc_idx, job_num]

    current_time = 0              # the simulation clock; starts at time 0
    schedule_feasible = True      # True = no deadline missed yet (still "feasible")
    first_miss_time = -1          # the clock time of the first miss (-1 = none yet)
    first_miss_process = -1       # the ID of the process that missed first (-1 = none)
    total_cpu_time = 0            # running total of time units the CPU was busy
    just_switched = False  # context switch
    # just_switched is a flag (True/False) marking that we changed jobs and may owe overhead.

    # main loop
    # keep going while the clock is below max_time AND we haven't found an infeasible schedule.
    while current_time < max_time and schedule_feasible == True:

        # earliest next process arrival
        # We need to find the SOONEST upcoming event so we can jump the clock to it.
        # Start the candidate higher than any real time so any real value beats it.
        next_arrival_time = max_time + 1  
        # check every process p to find the smallest next_release_time that is still
        # in the future window (less than max_time).
        for p in range(n):
            if next_release_time[p] < next_arrival_time and next_release_time[p] < max_time:
                next_arrival_time = next_release_time[p]

        # when current job finishes use now + remaining service
        # if a job is running, it will finish after "remaining service" more time units.
        # running[4] is the remaining time of the running job (index 4 in its list).
        if running is not None:
            completion_time = current_time + running[4]
        else:
            # no job running, so set completion beyond the window (never happens).
            completion_time = max_time + 1

        # earliest next deadline
        # find the soonest deadline-check time among all pending deadline_events.
        next_deadline_time = max_time + 1
        for d in range(len(deadline_events)):
            if deadline_events[d][0] < next_deadline_time:
                next_deadline_time = deadline_events[d][0]

        # check if nothing left to do
        # if no future arrivals, nothing running, nothing waiting, and no deadlines pending,
        # then the simulation has nothing more to do, so we stop ("break" exits the loop).
        if next_arrival_time > max_time and running is None and len(ready_queue) == 0 and len(deadline_events) == 0:
            break

        # check which event is first
        # completion checked before deadline so on-time finish count
        # the next thing to happen is whichever of the three is soonest. min(...) picks
        # the smallest of the three candidate times.
        next_event_time = min(next_arrival_time, completion_time, next_deadline_time)

        # if the soonest event is beyond the window, but there is still work in progress,
        # clamp the clock to max_time so we advance any running job up to the limit.
        if next_event_time > max_time:
            if running is not None or len(ready_queue) > 0:
                next_event_time = max_time
            else:
                break  # truly nothing left, stop the loop

        # advance time
        # how much time will pass between now and the next event.
        time_passed = next_event_time - current_time
        # if a job is running, it used the CPU for that whole gap, so subtract that
        # time from its remaining work and add it to the busy-time total.
        if running is not None:
            running[4] = running[4] - time_passed  # decr remaining
            total_cpu_time = total_cpu_time + time_passed

        # move the simulation clock forward to the event time.
        current_time = next_event_time

        # add context switch overhead
        # it is 0, but  added for consistency
        # if there is overhead AND we just switched jobs, charge that extra cost now:
        # push the clock forward and count it as busy CPU time, then clear the flag.
        if overhead > 0 and just_switched:
            current_time = current_time + overhead
            total_cpu_time = total_cpu_time + overhead
            just_switched = False

        # job completion 
        # a job is done when its remaining time hits 0 (or below).
        if running is not None and running[4] <= 0:
            # record this job as finished using (process index, job number) as its identity.
            finished_jobs.add((running[1], running[2]))
            # store the finish time under the right process (running[1] is the process index).
            completed_jobs[running[1]].append(current_time)
            # the CPU is now free.
            running = None
            # if jobs are waiting, pick the best one to run next.
            if len(ready_queue) > 0:
                # sort the waiting jobs by priority (index 0). Lowest number = highest priority.
                ready_queue.sort(key=lambda x: x[0])
                # pop(0) removes and returns the FIRST (best) job from the queue.
                next_job = ready_queue.pop(0)
                # copy that job into "running" so the CPU starts executing it.
                running = [next_job[0], next_job[1], next_job[2], next_job[3], next_job[4]]
                # mark that we switched jobs (relevant for overhead charging).
                just_switched = True

        # process arrivals 
        # check each process: is it time for it to release a new job right now?
        for p in range(n):
            if next_release_time[p] == current_time and current_time < max_time:
                # increase this process's job counter and remember the new job's number.
                job_number[p] = job_number[p] + 1
                job_num = job_number[p]

                # relative deadline is column index 2 of the process row.
                relative_deadline = processes[p][2]
                # absolute deadline = the clock time by which this job must finish.
                abs_deadline = current_time + relative_deadline

                # choose the priority value based on the scheduling policy:
                if policy == "RM":
                    priority_value = processes[p][3]  # period       (shorter period = higher priority)
                elif policy == "DM":
                    priority_value = processes[p][2]  # relative deadline (shorter = higher priority)
                elif policy == "EDF":
                    priority_value = abs_deadline     # earliest absolute deadline = highest priority
                else:
                    priority_value = 0                # fallback if policy is unknown

                # how much CPU time this job needs (service time, column index 4).
                service_val = processes[p][4]
                # add the new job to the ready queue with all its info.
                ready_queue.append([priority_value, p, job_num, abs_deadline, service_val])
                # schedule a deadline check for this job at its absolute deadline.
                deadline_events.append([abs_deadline, p, job_num])
                # set when this process will release its NEXT job (one period later).
                next_release_time[p] = current_time + processes[p][3]

        #preemption check
        # preemption = interrupting the running job because a more urgent one arrived.
        if running is not None and len(ready_queue) > 0:
            # sort waiting jobs so the most urgent is at the front.
            ready_queue.sort(key=lambda x: x[0])
            # if the best waiting job has higher priority (smaller number) than the
            # running job's priority (running[0]), swap them.
            if ready_queue[0][0] < running[0]:
                # put the current job back into the waiting room.
                ready_queue.append(running)
                # re-sort so ordering stays correct.
                ready_queue.sort(key=lambda x: x[0])
                # take the most urgent job and make it the new running job.
                next_job = ready_queue.pop(0)
                running = [next_job[0], next_job[1], next_job[2], next_job[3], next_job[4]]
                just_switched = True  # we switched, so note it for overhead

        #  deadline check
        # walk through all pending deadline events and check the ones due right now.
        i = 0
        while i < len(deadline_events):
            # is this deadline event due at the current clock time?
            if deadline_events[i][0] == current_time:
                de_pid = deadline_events[i][1]   # which process this deadline belongs to
                de_job = deadline_events[i][2]   # which job number it is
                # if that exact job is NOT in the finished set, it missed its deadline.
                if (de_pid, de_job) not in finished_jobs:
                    # record the FIRST miss specially (used in the report).
                    if schedule_feasible == True:
                        schedule_feasible = False
                        first_miss_time = current_time
                        first_miss_process = processes[de_pid][0]
                    # always log the miss time under the right process.
                    missed_deadlines[de_pid].append(current_time)
                # remove this deadline event whether it was met or missed; it's handled.
                deadline_events.pop(i)
            else:
                # not due yet: move to the next event (only advance i when we don't pop).
                i = i + 1

        # start idle cpu if jobs waiting 
        # if the CPU is free but jobs are waiting, start the highest-priority one.
        if running is None and len(ready_queue) > 0:
            ready_queue.sort(key=lambda x: x[0])
            next_job = ready_queue.pop(0)
            running = [next_job[0], next_job[1], next_job[2], next_job[3], next_job[4]]

        # if we discovered an infeasible schedule (a miss), stop simulating.
        if schedule_feasible == False:
            break

    # after the loop: compute CPU utilization = busy time / total elapsed time.
    # guard against dividing by zero in case current_time is still 0.
    if current_time > 0:
        cpu_utilization = total_cpu_time / current_time
    else:
        cpu_utilization = 0.0

    # return all the results bundled into a dictionary (key -> value pairs).
    # The caller can look up each piece by name, e.g. result["feasible"].
    return {
        "feasible": schedule_feasible,          # did the whole window pass with no miss?
        "first_miss_time": first_miss_time,     # when the first miss happened (-1 = none)
        "first_miss_process": first_miss_process, # which process missed first
        "completed_jobs": completed_jobs,       # finish times per process
        "missed_deadlines": missed_deadlines,   # miss times per process
        "cpu_utilization": cpu_utilization,     # fraction of time the CPU was busy
        "total_cpu_time": total_cpu_time,       # total busy time units
        "simulation_time": current_time,        # the clock value when we stopped
        "max_time": max_time                    # the configured time limit
    }



# =============================================================================
# FUNCTION 3: write the results out to a text file the grader can read
# =============================================================================
def write_output_file(results, processes, filename):

    # open the file in "w" mode = "write". This CREATES the file (or erases an
    # existing one) so we can write fresh contents into it.
    f = open(filename, "w")

    # f.write(...) puts text into the file. "\n" means "newline" (start a new line).
    f.write("Realtime schedule simulator result\n")
    f.write("===============================\n")
    f.write("course: CS-305 - assignment 3\n")
    f.write("\n")

    # the three policies we want to report, in this order.
    policies = ["DM", "RM", "EDF"]

    # loop over each policy name and write its section.
    for policy in policies:
        # look up the result dictionary for this policy (built earlier in main()).
        r = results[policy]

        # write a header for this policy's section.
        f.write(policy + " Results:\n")
        f.write("-----------\n")

        # if the schedule was feasible, say so; otherwise report the first miss.
        if r["feasible"] == True:
            # str(...) turns numbers into text so they can be joined with strings.
            f.write("Schedule is feasible across the full " + str(r["max_time"]) + "-unit window.\n")
            f.write("No deadlines were missed during the simulation period.\n")
        else:
            f.write("Schedule feasible from 0 to " + str(r["first_miss_time"]) + " units. ")
            f.write("At " + str(r["first_miss_time"]) + ", process " + str(r["first_miss_process"]) + " did not meet deadline.\n")

        # write the CPU stats. int(...) drops any decimal part; round(...) keeps 2 decimals.
        f.write("CPU time took " + str(int(r["total_cpu_time"])) + " units. ")
        f.write("CPU utilization: " + str(round(r["cpu_utilization"] * 100, 2)) + "%\n")

        # loop over every process to write its per-process summary line.
        for i in range(len(processes)):
            # pull each field out of the process row by its column index.
            pid = processes[i][0]      # process ID
            arrival = processes[i][1]  # arrival time
            dl = processes[i][2]       # deadline
            period = processes[i][3]   # period
            service = processes[i][4]  # service time

            # the list of times this process finished its jobs.
            finish_times = r["completed_jobs"][i]
            # build a single comma-separated string of those finish times.
            finish_str = ""
            for j in range(len(finish_times)):
                if j > 0:
                    finish_str = finish_str + ", "   # add a comma before all but the first
                finish_str = finish_str + str(finish_times[j])
            # if the process never finished anything, show "N/A" instead of blank.
            if finish_str == "":
                finish_str = "N/A"

            # write the full line describing this process and its finish times.
            f.write("Process " + str(pid) + ": ")
            f.write("Arrival Time: " + str(arrival) + ", ")
            f.write("Service: " + str(service) + ", ")
            f.write("Deadline: " + str(dl) + ", ")
            f.write("Period: " + str(period) + ", ")
            f.write("finish: " + finish_str + ".\n")

        # blank line to separate this policy's section from the next one.
        f.write("\n")

    # close the file so everything we wrote is saved to disk.
    f.close()



# =============================================================================
# FUNCTION 4: main() ties everything together; it's the program's entry point
# =============================================================================
def main():

    # the name of the file we read the process data from.
    input_filename = "input.txt"
    # print(...) shows text in the terminal so we can see progress while it runs.
    print("reading input file: " + input_filename)
    # call function 1 and unpack its three return values into three variables at once.
    num_proc, overhead, processes = read_input_file(input_filename)

    # show what we read, so we can sanity-check it.
    print("overhead: " + str(overhead))
    print("number of processes: " + str(num_proc))
    print("===================================")

    # an empty dictionary that will hold one result per policy.
    results = {}

    # run the simulation three times, once per policy, each with its own time limit.
    print("### running DM simulation")
    results["DM"] = run(processes,  overhead, "DM", 413)

    print("### running RM simulation")
    results["RM"] = run(processes,  overhead, "RM", 101)

    print("### running EDF simulation")
    results["EDF"] = run(processes,  overhead, "EDF", 500)

    # write all three results into the output file.
    output_filename = "output.txt"
    print("==================================")
    print("saving results to " + output_filename)
    write_output_file(results, processes, output_filename)

    # final message confirming the program finished.
    print("Done!, see " + output_filename + " for result")



# This special check means: "only run main() if this file was launched directly,
# not if it was imported by another file." It's the standard Python entry point.
if __name__ == "__main__":
    main()
