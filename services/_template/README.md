# Service template

Each service owns its process, dependencies, container build, tests, and
Kubernetes chart values. Shared code is limited to versioned contracts; a
service must not import another service's package.

When activating a service, copy only this boundary and implement the task-
specific behavior. Do not copy provider, database, credential, or deployment
details from another service.
