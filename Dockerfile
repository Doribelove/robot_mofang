ARG BASE=python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
FROM ${BASE} AS solver
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /build
ADD --checksum=sha256:b77435d7b0e93e9c7963e487e8cc3820540bd1c9bb9fe5665999d3a8deac9ee6 \
    https://files.pythonhosted.org/packages/b3/b6/3fe5719527e4691aaa7da5e74426f62e71e833767d8a8b9d48b5f3cbb9fb/kociemba-1.2.1.tar.gz ./
RUN tar -xzf kociemba-1.2.1.tar.gz && chmod 644 kociemba-1.2.1.tar.gz \
    && cd kociemba-1.2.1/kociemba \
    && gcc -std=c99 -O3 -fsigned-char -D_XOPEN_SOURCE=700 -Ickociemba/include \
        ckociemba/*.c -o /build/kociemba \
    && cp -r cprunetables /build/cache

FROM ${BASE}
LABEL org.opencontainers.image.title="Robot Mofang" \
      org.opencontainers.image.source="https://github.com/Doribelove/robot_mofang" \
      org.opencontainers.image.description="Solve a 3x3 cube and replay dual-arm wrist and gripper commands offline."
# Keep the standalone solver, its sources and its license together in the image.
COPY --from=solver /build/kociemba /opt/kociemba/kociemba
COPY --from=solver /build/cache /opt/kociemba/cache
COPY --from=solver /build/kociemba-1.2.1.tar.gz /usr/share/doc/kociemba/
COPY --from=solver /usr/share/common-licenses/GPL-2 /usr/share/doc/kociemba/COPYING
WORKDIR /app
COPY src/jixiecost.py src/
COPY tools/cube_robot.py tools/cube_model.py tools/cube_replay.html tools/trace_moves.py tools/
USER 65532:65532
ENTRYPOINT ["python", "-I", "-S", "-B", "-X", "utf8", "/app/tools/cube_robot.py"]
