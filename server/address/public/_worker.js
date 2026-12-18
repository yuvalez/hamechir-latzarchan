// The public address of the scores service: passes every request to the Worker in the folder above.
export default { fetch: (request, env) => env.SCORES.fetch(request) }
