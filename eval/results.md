# Evaluation results

2026-12-09, 27 questions, k = 4, LLM: openai/gpt-oss-120b

| Metric | Value |
| --- | --- |
| Hit@4 (file and page) | 82% |
| Source hit@4 (file only) | 100% |
| MRR | 0.56 |
| Answer accuracy | 65% |
| "I don't know" accuracy | 100% |
| Average retrieval latency | 0.026 s |
| Average answer latency | 2.74 s |
| Failed LLM calls | 0 |

| Question | Hit | Rank | Answer correct |
| --- | --- | --- | --- |
| How much real-world audio was the Oticon More's neural network trained on? | no | - | no |
| How much finer is MoreSound Amplifier's frequency detail than the older Speech Guard system? | yes | 3 | no |
| Which codec does Auracast use, and what quality setting is every broadcaster obliged to offer? | yes | 1 | yes |
| What new guidance came with version 2 of the Auracast overview document? | no | - | no |
| Why is there extra audio delay with a pair of Classic Bluetooth earbuds? | yes | 3 | yes |
| What can building installers leave out if ceiling and PA loudspeakers pick up Auracast? | yes | 3 | yes |
| Roughly how many active slaves can one BLE master handle, and how often can it address one? | yes | 1 | yes |
| How much traffic can a BLE connection carry before its encryption key has to be replaced, and how long would that take flat out? | yes | 1 | yes |
| Which Bluetooth LE PHY is mandatory for all devices, and what is its symbol rate? | yes | 1 | yes |
| Why does a BLE advertiser randomise its timing a little, and by how much at most? | yes | 1 | yes |
| Which fixed microphone pattern suppresses the most noise when it comes from everywhere, and at what angle does it cancel sound completely? | yes | 1 | no |
| What's wrong with training a hearing aid's noise reduction network on mixes of public speech and noise clips? | yes | 2 | no |
| What's the longest keep alive a client can set in MQTT, in hours and minutes? | yes | 1 | no |
| Which ports should I open in the firewall for plain and encrypted MQTT? | yes | 3 | yes |
| Which MQTT QoS level should I pick if messages can't be lost or repeated, and what does it cost me? | no | - | yes |
| What do I lose on the STM32F401 if I turn off its internal reset circuit? | yes | 3 | yes |
| Which SPI ports on the STM32F401 are the quickest, and how fast are they compared with the rest? | yes | 3 | yes |
| What is the largest LoRaWAN payload at spreading factor 12? | - | - | yes |
| How do I set the replication factor of a Kafka topic? | - | - | yes |
| How many hours does the Oticon More battery last on one charge? | - | - | yes |
| What is the maximum CPU clock speed of the STM32F411? | - | - | yes |
| Which features of the Oticon Intent use its 4D sensor? | - | - | yes |
| What did MQTT version 3.1.1 change in the CONNECT packet compared with 3.1? | - | - | yes |
| What is the maximum data rate of Bluetooth Classic EDR at 3 Mbps mode in real throughput for hearing aids? | - | - | yes |
| How long does an Oticon More hearing aid take to fully recharge? | - | - | yes |
| Which LE Audio codec settings does Apple's iPhone use for Auracast by default? | - | - | yes |
| How much flash memory does the STM32F407 have? | - | - | yes |
