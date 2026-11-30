platform = --python-platform x86_64-manylinux2014 --python-version 3.14 --only-binary :all:

# Common layer commands
lock.common:
	uv pip compile common/pyproject.toml $(platform) --output-file common/pylock.toml
build.common:
	rm -rf common/build
	uv pip install --requirements common/pylock.toml --target common/build/python $(platform)
	uv pip install ./common --target common/build/python --no-deps --reinstall --python 3.14
