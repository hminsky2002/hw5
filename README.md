# RIPv2 Mini Assignment
Harry Minsky, done for Henning Schulzrines CSEE4119 Networks course.

The first four parts can be tested through running [part1_through_4.py](part1_through_4.py), assuming you have a python environment with the mininet package installed. Part 5, which invokes a weight-aware RIP algorithim, is runnable through [part5.py](part5.py). A few changes were made to the example [rip.py](rip.py) file, namely those that support non-1 weights. Note that to accurately test `pingall`, you should use part5.py!

## part 1
I set up links between nodes as per the diagram, and verified that ip addresses of links are accurate within subnets. 

see results in [part1.txt](part1.txt)

## part 2
Ran ping from every node to every other node, see results in [part2.txt](part2.txt). As expected, any ping that was not to a direct neighbor failed

## part 3
Brought in the rip.py code from the example provided, set it up on three nodes. Ran tcpdump on a node before starting the rip.py program, and recorded .pcap file (see [part3_u_rip.pcap], [part3_v_rip.pcap], [part3_w_rip.pcap])

## part 4
Let rip.py run and checked for each node if they had a path to each other node (using route -n). Minimum hop algorithim. See route tables in [part4.txt](part4.txt)

## part 5
Let rip.py run with the weights loaded, modified rip.py slightly to account for greater-than-1 weights. See route tables in [part5.txt](part5.txt)


# Final Results

## Part 4: Unweighted RIP (all links cost 1)

| From | To | Path | Hops |
|------|-----|------|------|
| u | v | u → v (direct via 172.16.12.0) | 1 |
| u | w | u → w (direct via 172.16.13.0) | 1 |
| u | x | u → x (direct via 172.16.14.0) | 1 |
| u | y | u → w → y (via 10.0.0.3 to 172.16.35.0) | 2 |
| u | z | u → w → z (via 10.0.0.3 to 172.16.36.0) | 2 |
| v | u | v → u (direct via 172.16.12.0) | 1 |
| v | w | v → w (direct via 172.16.23.0) | 1 |
| v | x | v → x (direct via 172.16.24.0) | 1 |
| v | y | v → w → y (via 172.16.23.3 to 172.16.35.0) | 2 |
| v | z | v → w → z (via 172.16.23.3 to 172.16.36.0) | 2 |
| w | u | w → u (direct via 172.16.13.0) | 1 |
| w | v | w → v (direct via 172.16.23.0) | 1 |
| w | x | w → x (direct via 172.16.34.0) | 1 |
| w | y | w → y (direct via 172.16.35.0) | 1 |
| w | z | w → z (direct via 172.16.36.0) | 1 |
| x | u | x → u (direct via 172.16.14.0) | 1 |
| x | v | x → v (direct via 172.16.24.0) | 1 |
| x | w | x → w (direct via 172.16.34.0) | 1 |
| x | y | x → y (direct via 172.16.45.0) | 1 |
| x | z | x → y → z (via 172.16.45.5 to 172.16.56.0) | 2 |
| y | u | y → w → u (via 172.16.35.3 to 172.16.13.0) | 2 |
| y | v | y → w → v (via 172.16.35.3 to 172.16.23.0) | 2 |
| y | w | y → w (direct via 172.16.35.0) | 1 |
| y | x | y → x (direct via 172.16.45.0) | 1 |
| y | z | y → z (direct via 172.16.56.0) | 1 |
| z | u | z → w → u (via 172.16.36.3 to 172.16.13.0) | 2 |
| z | v | z → w → v (via 172.16.36.3 to 172.16.23.0) | 2 |
| z | w | z → w (direct via 172.16.36.0) | 1 |
| z | x | z → w → x (via 172.16.36.3 to 172.16.34.0) | 2 |
| z | y | z → y (direct via 172.16.56.0) | 1 |

## Part 5: Weighted RIP

**Link costs:**
- hu ↔ hw: 5
- hu ↔ hx: 1
- hu ↔ hv: 2
- hv ↔ hx: 2
- hv ↔ hw: 3
- hx ↔ hw: 3
- hw ↔ hy: 1
- hw ↔ hz: 5
- hy ↔ hz: 2
- hx ↔ hy: 1

| From | To | Path | Total Cost |
|------|-----|------|------------|
| hu | hv | hu → hv (direct via 172.16.12.0) | 2 |
| hu | hw | hu → hx → hw (via 172.16.14.4 to 172.16.34.0) | 4 |
| hu | hx | hu → hx (direct via 172.16.14.0) | 1 |
| hu | hy | hu → hx → hy (via 172.16.14.4 to 172.16.45.0) | 2 |
| hu | hz | hu → hx → hy → hz (via 172.16.14.4 to 172.16.56.0) | 4 |
| hv | hu | hv → hu (direct via 172.16.12.0) | 2 |
| hv | hw | hv → hw (direct via 172.16.23.0) | 3 |
| hv | hx | hv → hx (direct via 172.16.24.0) | 2 |
| hv | hy | hv → hw → hy (via 172.16.23.3 to 172.16.35.0) | 4 |
| hv | hz | hv → hw → hz (via 172.16.23.3 to 172.16.36.0) | 8 |
| hw | hu | hw → hy → hx → hu (via 172.16.35.5 to 172.16.14.0) | 3 |
| hw | hv | hw → hv (direct via 172.16.23.0) | 3 |
| hw | hx | hw → hy → hx (via 172.16.35.5 to 172.16.45.0) | 2 |
| hw | hy | hw → hy (direct via 172.16.35.0) | 1 |
| hw | hz | hw → hy → hz (via 172.16.35.5 to 172.16.56.0) | 3 |
| hx | hu | hx → hu (direct via 172.16.14.0) | 1 |
| hx | hv | hx → hv (direct via 172.16.24.0) | 2 |
| hx | hw | hx → hw (direct via 172.16.34.0) | 3 |
| hx | hy | hx → hy (direct via 172.16.45.0) | 1 |
| hx | hz | hx → hy → hz (via 172.16.45.5 to 172.16.56.0) | 3 |
| hy | hu | hy → hx → hu (via 172.16.45.4 to 172.16.14.0) | 2 |
| hy | hv | hy → hx → hv (via 172.16.45.4 to 172.16.24.0) | 3 |
| hy | hw | hy → hw (direct via 172.16.35.0) | 1 |
| hy | hx | hy → hx (direct via 172.16.45.0) | 1 |
| hy | hz | hy → hz (direct via 172.16.56.0) | 2 |
| hz | hu | hz → hy → hx → hu (via 172.16.56.5 to 172.16.14.0) | 4 |
| hz | hv | hz → hy → hx → hv (via 172.16.56.5 to 172.16.24.0) | 5 |
| hz | hw | hz → hy → hw (via 172.16.56.5 to 172.16.35.0) | 3 |
| hz | hx | hz → hy → hx (via 172.16.56.5 to 172.16.45.0) | 3 |
| hz | hy | hz → hy (direct via 172.16.56.0) | 2 |

## Success of RIP

| Route | Part 4 (Unweighted) | Part 5 (Weighted) |
|-------|---------------------|-------------------|
| u → w | u → w (direct, 1 hop) | hu → hx → hw (cost 4, avoids expensive u-w link of 5) |
| u → z | u → w → z (2 hops) | hu → hx → hy → hz (cost 4, avoids w-z link of 5) |
| w → x | w → x (direct, 1 hop) | hw → hy → hx (cost 2, cheaper than direct w-x of 3) |
| w → u | w → u (direct, 1 hop) | hw → hy → hx → hu (cost 3, avoids expensive w-u of 5) |
| w → z | w → z (direct, 1 hop) | hw → hy → hz (cost 3, avoids direct w-z of 5) |
| z → w | z → w (direct, 1 hop) | hz → hy → hw (cost 3, avoids direct z-w of 5) |
| z → x | z → w → x (2 hops) | hz → hy → hx (cost 3, goes through y instead of w) |

The weighted routing was able to navigate around the expensive links (u-w: 5, w-z: 5), switching from a least-hops to a lowest weight algo!
