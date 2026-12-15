# Experimental observation compaction

Mini Fox Agent can shorten old, successful command observations before sending the
history to the model. The default is disabled. This experiment requires no
additional model, tool, or runtime dependency.

Enable it with the existing CLI configuration mechanism:

```bash
fox -c mini.yaml -c agent.compact_observation_chars=1500 -c agent.compact_keep_recent=4
```

- `compact_observation_chars`: combined character budget for the head and tail of
  each selected rendered observation, excluding the small JSON summary overhead.
  Zero disables the feature.
- `compact_keep_recent`: number of latest observations kept verbatim, including
  failed observations. Default: 4.
- System and initial task messages, assistant messages, errors, user
  clarifications, and structured or multimodal content are not compacted.
- The model sees a valid JSON summary of the original rendered observation.
  Tool roles and call IDs stay unchanged. No hidden raw command output is
  reintroduced.
- The saved trajectory retains the original messages and configuration. The
  model-input view can be reconstructed from each history prefix using the
  same version of the algorithm.
- This is not a total-context or token limit. It does not summarize reasoning
  or guarantee a particular token reduction. Earlier evidence can be lost from
  the active view, and modifying old messages can reduce prompt-cache hits.

Use the default configuration as the control in paired benchmark runs.
Evaluate success rate, input/output tokens, cached tokens, cost and wall time
before enabling this feature for ordinary use. No quality gain is claimed yet.
