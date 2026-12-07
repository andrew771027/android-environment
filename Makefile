PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)

SERIAL=emulator-5554

.PHONY: \
	bootstrap \
	install-sdk \
	install-build-tools \
	validate-build-tools \
	create-avd \
	acceleration-check \
	kvm-check \
	unit-test \
	smoke \
	hosted-emulator-ci \
	hosted-ci-check \
	device-inventory \
	device-select \
	emulator-start \
	emulator-wait \
	emulator-status \
	emulator-stop \
	emulator-reset \
	headless-smoke \
	headless-start \
	headless-status \
	headless-stop \
	physical-device-check \
	physical-device-facts \
	fastboot-check \
	usb-diagnostics \
	adb-connection \
	adb-recover \
	adb-server-restart \
	doctor \
	validate \
	devices \
	shell \
	clean

adb-connection:
	./scripts/adb_connection_check.sh "$(SERIAL)"

adb-recover:
	./scripts/adb_recover.sh "$(SERIAL)"

adb-server-restart:
	adb kill-server
	adb start-server

acceleration-check:
	./scripts/check_acceleration.sh


bootstrap:
	./scripts/bootstrap.sh

install-build-tools:
	./scripts/install_build_tools.sh

validate-build-tools:
	./scripts/validate_build_tools.sh

kvm-check:
	./scripts/check_kvm.sh

install-sdk:
	./scripts/install_sdk.sh

create-avd:
	./scripts/create_avd.sh

smoke:
	./scripts/smoke_test.sh

device-inventory:
	./scripts/device_inventory.sh

device-select:
	./scripts/select_device.sh "$(SERIAL)"

emulator-start:
	./scripts/start_emulator.sh

emulator-wait:
	./scripts/wait_for_emulator.sh

emulator-status:
	./scripts/emulator_status.sh

emulator-stop:
	./scripts/stop_emulator.sh --owned

emulator-reset:
	./scripts/reset_emulator.sh

headless-smoke:
	./scripts/headless_start.sh
	./scripts/smoke_test.sh

headless-start:
	./scripts/headless_start.sh

headless-status:
	./scripts/headless_status.sh

headless-stop:
	./scripts/headless_stop.sh

hosted-emulator-ci:
	./scripts/ci_headless_smoke.sh

hosted-ci-check:
	./scripts/check_hosted_ci.sh

physical-device-check:
	./scripts/physical_device_check.sh "$(SERIAL)"

physical-device-facts:
	./scripts/physical_device_facts.sh "$(SERIAL)"

fastboot-check:
	./scripts/fastboot_check.sh "$(SERIAL)"

usb-diagnostics:
	./scripts/usb_diagnostics.sh



doctor:
	./scripts/doctor.sh

validate:
	./scripts/validate_environment.sh

devices:
	adb devices

shell:
	adb shell

unit-test:
	"$(PYTHON)" -m pytest -q -m "not integration" tests

integration-test:
	"$(PYTHON)" -m pytest -q -m integration tests

clean:
	./scripts/cleanup.sh
