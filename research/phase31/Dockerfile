# Additional Blender distribution is obtained from its official checksum-verified archive.
FROM bsl-studio:0.3
USER root
RUN apt-get update && apt-get install -y --no-install-recommends \
    libsm6 libice6 libxi6 libxrender1 libxkbcommon0 libegl1 xvfb xauth libgl1-mesa-dri \
    && rm -rf /var/lib/apt/lists/*
COPY --from=blender_dist blender-4.5.3-linux-x64.tar.xz /tmp/blender.tar.xz
RUN echo "975c58fcb244273838534bba771e64ad87739216b0f9b39a888531a49a72d845  /tmp/blender.tar.xz" | sha256sum -c - \
    && python -c "import tarfile,pathlib; tarfile.open('/tmp/blender.tar.xz').extractall('/opt', filter='data'); pathlib.Path('/opt/blender-4.5.3-linux-x64').rename('/opt/blender')" \
    && rm /tmp/blender.tar.xz
COPY --chown=app:app backend/ /app/
COPY --chown=app:app research/phase31/ /quality-tools/
ENV BLENDER_PHASE31=/opt/blender/blender
USER app
CMD ["python", "-m", "studio.phase31_cli", "build"]
