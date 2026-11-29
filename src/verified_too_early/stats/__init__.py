"""Statistical procedures: classical baselines, e-processes, and confidence sequences.

Conventions used throughout:

* observations ``x`` are arrays of shape ``(..., T)`` with values in ``[0, 1]``;
* ``looks`` are the cumulative observation counts at the end of each scale step, so
  ``looks[k - 1]`` observations have been seen after step ``k``;
* a verification time ``tau`` is the 1-based scale step at which a procedure first declares
  the claim verified, or ``inf`` if it never does.
"""
