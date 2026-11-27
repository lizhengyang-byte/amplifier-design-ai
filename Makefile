PY ?= python3

.PHONY: all check sim sizing clean

all: check

# 重跑全部测试台、出图、写 results/metrics.json；不达标返回 1
check:
	$(PY) scripts/run_design.py --check

sim:
	$(PY) scripts/run_design.py

# 从规格出发手算解析初值
sizing:
	$(PY) scripts/design_sizing.py

clean:
	rm -f results/raw/*.txt results/netlists/*.sp results/figures/*.png results/figures/*.svg
