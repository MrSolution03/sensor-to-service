---------------------------- MODULE Telemetry ----------------------------
EXTENDS Naturals, Sequences
CONSTANTS N, AckEarly            \* number of readings; TRUE switches the bug on
VARIABLES next, queue, msg, ack, stored
vars == <<next, queue, msg, ack, stored>>

Init == next = 1 /\ queue = <<>> /\ msg = 0 /\ ack = 0 /\ stored = {}

Sample == next <= N /\ next' = next + 1 /\ queue' = Append(queue, next)
          /\ UNCHANGED <<msg, ack, stored>>
Send   == queue # <<>> /\ msg = 0 /\ ack = 0 /\ msg' = Head(queue)
          /\ UNCHANGED <<next, queue, ack, stored>>
Lose   == msg # 0 /\ msg' = 0 /\ UNCHANGED <<next, queue, ack, stored>>
Store  == msg # 0 /\ stored' = stored \cup {msg} /\ ack' = msg /\ msg' = 0
          /\ UNCHANGED <<next, queue>>
Early  == AckEarly /\ msg # 0 /\ ack' = msg /\ msg' = 0
          /\ UNCHANGED <<next, queue, stored>>
LoseAck == ack # 0 /\ ack' = 0 /\ UNCHANGED <<next, queue, msg, stored>>
GetAck == ack # 0 /\ queue' = Tail(queue) /\ ack' = 0
          /\ UNCHANGED <<next, msg, stored>>

Next == Sample \/ Send \/ Lose \/ Store \/ Early \/ LoseAck \/ GetAck
\* Fairness: something that stays possible again and again finally happens.
Spec == Init /\ [][Next]_vars /\ WF_vars(Sample) /\ WF_vars(Send)
        /\ SF_vars(Store) /\ SF_vars(GetAck)

InQueue(r) == \E i \in 1..Len(queue) : queue[i] = r
NoLoss == \A r \in 1..(next - 1) : InQueue(r) \/ r \in stored     \* safety
AllArrive == <>(stored = 1..N)                                    \* liveness
==========================================================================
