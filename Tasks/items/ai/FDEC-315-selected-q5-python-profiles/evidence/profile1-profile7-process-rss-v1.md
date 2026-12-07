# FDEC-315 observed process RSS in profiles 1 and 7

The saved request records for the two completed 24-input cases contain
`getrusage(RUSAGE_SELF).ru_maxrss` snapshots. Their largest recorded values
were 819,484 KiB for the first general role alone and 1,205,088 KiB for the
three-role case. On this Linux host this is the cumulative maximum RSS of the
Python process, including its native threads, at each snapshot; it is not the
memory cost of an individual request, a sum across processes or a cgroup peak.
The snapshots precede final input verification and may omit a later process
peak. The independently observed cgroup peaks, including verification and
filesystem cache, are recorded in the corresponding result notes.

Recorded candidate preparation took approximately 7.65 and 7.50 seconds, and
worker startup approximately 0.57 and 0.75 seconds, respectively. Those
intervals begin after preliminary input verification and do not represent total
process startup time. A separate reviewer independently recalculated the
aggregates without rerunning the model. These measurements do not establish
service capacity or correctness on real email.
