const NARRATING =
  /^\s*(Step \d+\b|Initiali[sz]e (the|a)\b|Import (the|all)\b|Define (the|a)\b|Create (the|a)\b|Set (the|up)\b|Get (the|all)\b|Check if\b|Handle (the|a)\b|Helper (function|to)\b|Call (the|a)\b|Return (the|a)\b|Loop (over|through)\b|Update (the|a)\b)/i;

export default {
  meta: { name: "ocelescope" },
  rules: {
    "no-narrating-comments": {
      create(context) {
        return {
          Program() {
            for (const comment of context.sourceCode.getAllComments()) {
              if (comment.type === "Line" && NARRATING.test(comment.value)) {
                context.report({
                  node: comment,
                  message:
                    "This comment restates the code. Delete it, or say why the code is this way.",
                });
              }
            }
          },
        };
      },
    },
  },
};
