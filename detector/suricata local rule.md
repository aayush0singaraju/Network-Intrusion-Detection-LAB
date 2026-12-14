```bash
alert tcp any any -> $HOME_NET any (msg:"LAB possible port scan"; flags:S; detection_filter:track by_src, count 15, seconds 10; sid:1000001; rev:1;)
```
