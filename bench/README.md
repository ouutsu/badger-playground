# Runs on a real x86-64 machine

This branch only exists to run our programs on GitHub's free x86-64 machine (Phase 2 spec, choice 13). `bin/` holds
programs that were built in our VM, where the proofs are checked; the compiler isn't on GitHub. A push here runs
`run.sh`, which prints the processor, stops without AVX2, and runs the commands in `plan.txt`.
