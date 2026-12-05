# Environment approximating the one TDSM was developed and published with
# (Anaconda for Python 2.7, autumn 2015). Used only to regenerate golden files.
# The 2015 package builds live in Anaconda's archived "free" channel.
FROM continuumio/miniconda2:4.7.12
RUN conda config --set restore_free_channel true \
    && conda install -y -q python=2.7 numpy=1.9 scipy=0.16 pandas=0.16.2 libgfortran=1 xlrd=0.9 click \
    && conda clean -a -y -q
WORKDIR /work
