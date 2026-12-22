PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)

SERIAL=emulator-5554
FEATURE=android.hardware.camera
IMAGE_DIR=tests/fixtures/factory_image
PRODUCT=test_device

.DEFAULT_GOAL := adb-connection

.PHONY: \
	acceleration-check \
	adb-connection \
	adb-recover \
	adb-server-restart \
	bootloader-enter \
	bootloader-exit \
	bootloader-cycle \ 
	bootstrap \
	clean \
	create-avd \
	device-capabilities \
	device-inventory \
	device-require \
	device-select \
	devices \
	doctor \
	emulator-reset \
	emulator-start \
	emulator-status \
	emulator-stop \
	emulator-wait \
	factory-image-inspect \
	factory-image-validate \
	fastboot-check \
	headless-smoke \
	headless-start \
	headless-status \
	headless-stop \
	hosted-ci-check \
	hosted-emulator-ci \
	install-build-tools \
	install-sdk \
	kvm-check \
	physical-device-check \
	physical-device-facts \
	provisioning-check \
	shell \
	smoke \
	test-integration \
	test-unit \
	usb-diagnostics \
	validate \
	validate-build-tools

acceleration-check:
	./scripts/check_acceleration.sh

adb-connection:
	./scripts/adb_connection_check.sh "$(SERIAL)"

adb-recover:
	./scripts/adb_recover.sh "$(SERIAL)"

adb-server-restart:
	adb kill-server
	adb start-server

bootloader-enter:
	./scripts/bootloader_enter.sh "$(SERIAL)"

bootloader-exit:
	./scripts/bootloader_exit.sh "$(SERIAL)"

bootloader-cycle:
	./scripts/bootloader_cycle.sh "$(SERIAL)"

bootstrap:
	./scripts/bootstrap.sh

clean:
	./scripts/cleanup.sh

create-avd:
	./scripts/create_avd.sh

device-capabilities:
	./scripts/device_capabilities.sh "$(SERIAL)"

device-inventory:
	./scripts/device_inventory.sh

device-require:
	./scripts/require_capability.sh \
		"$(SERIAL)" \
		"$(FEATURE)"

device-select:
	./scripts/select_device.sh "$(SERIAL)"

devices:
	adb devices

doctor:
	./scripts/doctor.sh

emulator-reset:
	./scripts/reset_emulator.sh

emulator-start:
	./scripts/start_emulator.sh

emulator-status:
	./scripts/emulator_status.sh

emulator-stop:
	./scripts/stop_emulator.sh --owned

emulator-wait:
	./scripts/wait_for_emulator.sh

factory-image-inspect:
	python scripts/inspect_factory_image.py \
		"$(IMAGE_DIR)"


factory-image-validate:
	python scripts/validate_factory_image.py \
		"$(IMAGE_DIR)" \
		--expected-product "$(PRODUCT)"

fastboot-check:
	./scripts/fastboot_check.sh "$(SERIAL)"

headless-smoke:
	./scripts/headless_start.sh
	./scripts/smoke_test.sh

headless-start:
	./scripts/headless_start.sh

headless-status:
	./scripts/headless_status.sh

headless-stop:
	./scripts/headless_stop.sh

hosted-ci-check:
	./scripts/check_hosted_ci.sh

hosted-emulator-ci:
	./scripts/ci_headless_smoke.sh

install-build-tools:
	./scripts/install_build_tools.sh

install-sdk:
	./scripts/install_sdk.sh

kvm-check:
	./scripts/check_kvm.sh

physical-device-check:
	./scripts/physical_device_check.sh "$(SERIAL)"

physical-device-facts:
	./scripts/physical_device_facts.sh "$(SERIAL)"

provisioning-check:
	./scripts/provisioning_check.sh "$(SERIAL)"

shell:
	adb shell

smoke:
	./scripts/smoke_test.sh

test-integration:
	"$(PYTHON)" -m pytest -q -m integration tests

test-unit:
	"$(PYTHON)" -m pytest -q -m "not integration" tests

usb-diagnostics:
	./scripts/usb_diagnostics.sh

validate:
	./scripts/validate_environment.sh

validate-build-tools:
	./scripts/validate_build_tools.sh
