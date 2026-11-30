# NVPCF hook

`nvpcf_hook` catches NVIDIA's ACPI NVPCF CHANGE notifications. While the GPU is
runtime-suspended, it records them instead of calling NVIDIA's handler. When the
GPU wakes, a worker obtains a Linux runtime-PM reference and calls the original
handler. It obtains that reference only while the GPU is already active, so
ordinary delivery does not wake the GPU. Other ACPI event types use NVIDIA's
original path.

The hook has two more jobs on the same driver. It guards NVIDIA's shutdown of
the GPU against a hang ([Shutdown and locking](#shutdown-and-locking)), and it
corrects NVIDIA's suspend count after a hibernation that leaves it one too high
([NVIDIA's suspend count at thaw](#nvidias-suspend-count-at-thaw)).

CHANGE notifications do not include new power limits as a payload. One call can
therefore handle every request that was pending when delivery began. Requests
that arrive during the call remain pending for the next delivery.

The hook retains an NVIDIA kernel-client device reference so that the handler's
data remains allocated until delivery. A module reference alone would keep
NVIDIA's code loaded, but would not keep that data allocated.

## Requirements

The hook attaches only when these conditions hold:

- The read-only `expected_nvidia_build_id` parameter contains the GNU build ID
  checked by the loader, as 2 through 128 unseparated hex characters (1 through
  64 bytes). Both hex cases are accepted. Missing or malformed input fails
  module initialization.
- Exactly one NVIDIA display-class PCI device is present on the supported
  Lenovo Legion configuration described below. A second NVIDIA GPU appearing
  stops capture before its driver probe can replace NVIDIA's global ACPI context.
- The selected device is bound to a fully loaded `nvidia` module, with a readable
  `GPU UUID` in `/proc/driver/nvidia/gpus/<PCI address>/information`.
- Its power entry reports `Runtime D3 status: Enabled (fine-grained)`. The
  requested `DynamicPowerManagement` parameter is insufficient because
  initialization can fall back to disabled runtime PM.
- NVIDIA reports `UseKernelSuspendNotifiers=1`, and
  `/proc/driver/nvidia/suspend` is absent. Procfs-driven suspend is unsupported.
- The live ACPI device namespace does not contain `NVIF` or `WMMX` methods.
  Removing the global handlers early would also clear these cached legacy
  handles.
- The kernel supports x86-64, ftrace with register saving and instruction-pointer
  modification, kretprobes, system PM, tasks RCU and the required exported
  runtime-PM APIs and tracepoints. Kernel IBT and kernel CFI must be disabled;
  the private function-pointer calls have not been ported to those
  configurations. The build stops when `CONFIG_X86_KERNEL_IBT`,
  `CONFIG_CFI_CLANG` (6.8) or `CONFIG_CFI` (7.0) is set.
- NVIDIA retains the private function declarations and call boundaries described
  under [NVIDIA interfaces and compatibility checks](#nvidia-interfaces-and-compatibility-checks).
  Symbol resolution does not verify a C prototype.

The hook does not initialize the GPU itself. It needs an initialized GPU and a
readable cached UUID; otherwise it stays `waiting`. When another client
successfully initializes the GPU, the hook queues an attachment attempt. If that
client closes the GPU before the hook obtains its kernel-client device
reference, the hook continues waiting. Acquiring the reference can temporarily
wake the GPU.

## Supported PCI configuration

This hook supports the Legion 7 16IRX9 with DMI vendor `LENOVO`, product `83FD`
and product version `Legion 7 16IRX9`. Its NVIDIA `10de:2860` GPU must connect
directly to Intel `8086:a70d`, the CPU PEG root port on the root bus. Both devices
must have ACPI companions, and the GPU's firmware device must be a child of the
port's firmware device. PCIe endpoint and legacy-endpoint types are accepted;
the observed GPU is a legacy endpoint. Intermediate bridges, other hardware
identities, Thunderbolt, external-facing and untrusted paths are refused.

Linux normally leaves these PCI devices at `DEVICE_REMOVABLE_NOT_SUPPORTED`.
The absent `removable` sysfs file therefore does not mean fixed or removable.
That default is accepted only with the complete supported platform/path check.
An explicit `DEVICE_REMOVABLE_UNKNOWN` or `DEVICE_REMOVABLE` is refused even on
that platform; `DEVICE_FIXED` still needs the same hardware/path checks. The
hook does not modify Linux's classification.

On this Legion, the GPU's ACPI node has `_RMV` and ACPI eject methods, and its
CPU PEG port is hotplug-capable. These describe firmware methods and port
capabilities, not an external enclosure. The hook does not run those methods,
and it does not treat them as a sign that the GPU can be removed. It accepts
only the board configuration above.

In NVIDIA 615.71.09, `osinit.c:435-539` walks the upstream bridges and marks a
GPU external only when it finds an Intel Thunderbolt 3 bridge that NVIDIA's code
approves and a slot with hotplug and surprise-hotplug capability, possibly on
different bridges. NVIDIA's bridge-approval response is outside the available C
sources. `RmInitNvDevice` sets `nv->is_external_gpu` when the test succeeds
(`osinit.c:1288-1293`). This direct CPU PEG path has no intermediate Thunderbolt
bridge, and the tested 615.71.09 driver, GNU build ID
`b90b27f7877e92d38d7b045e3df6c91e381a42b1`, reports `is_external_gpu=0` for it.
NVIDIA's `nv-pci.c:2822-2859` uses the flag during removal: for a GPU that is
not external, removal waits until the GPU's usage count reaches zero.

Classification reads cached DMI, PCI and ACPI metadata. It checks registration
and disconnection without a configuration-space read. `pci_device_is_present`
reads Vendor/Device ID, so it is used only after power acquisition, not to reject
a sleeping endpoint during early admission. Refusal logs identify the failed
condition and relevant cached values without printing private kernel addresses.

## Loading and control commands

Use `load-hook.sh` to check the loaded NVIDIA driver build and pass its GNU build
ID as `expected_nvidia_build_id`. The loader must check the linked module,
kernel-open source and upstream dispatcher source as described below. A plain
module load without the checked build ID is rejected.

An installed-source correction must use a new DKMS/module version rather than
overwriting the registered source of an installed version. Building or installing
new source does not replace an already loaded helper; its device references and
guards still require the explicit detach/NVIDIA-exit sequence below.

The control device, `/dev/nvpcf-hook`, is accessible only to root. A successful
load can leave the hook `waiting`, and attachment attempted later can fail with
`unavailable`. Use `status` to check whether the hook is `active`. Status only
reads the hook's state: it does not attach, wake the GPU or retry failed delivery.
An asynchronous attachment failure reports its state and error in the kernel
log.

From the repository root:

```
sudo ./hook/nvpcf-hookctl status
sudo ./hook/nvpcf-hookctl prepare
sudo ./hook/nvpcf-hookctl detach
sudo ./hook/nvpcf-hookctl resume
sudo ./hook/nvpcf-hookctl acknowledge-loss
```

- `status` reads the state and counters.
- `prepare` deliberately wakes the GPU and attempts to deliver pending
  notifications while retaining the device reference and notification
  monitoring. Run it before a swap changes registration files, stops services
  or revokes client handles. It can fail. In `waiting` and `guard-only`, it can
  succeed while notification monitoring remains inactive.
- `detach` stops capture and resume triggers, waits for redirected calls and the
  hook's worker, and obtains an active Linux runtime-PM reference even if the
  pending count is zero. It flushes the final batch before removing the dispatch
  observer. It then releases the kernel-client device reference, frees the
  NVIDIA stack, releases the Linux runtime-PM reference and drops its NVIDIA
  module reference. While NVIDIA remains loaded, the hook stays `guard-only`.
- `resume` requests a check when attachment or revalidation is needed. After
  detach or device loss, initialization stays blocked until the worker confirms
  that the selected target and its driver are eligible. It then allows ordinary
  initialization and attempts attachment. The command can succeed in `waiting`;
  use `status` to check whether monitoring became active. Failed revalidation
  after system sleep retains the existing device reference and callback data.
- `acknowledge-loss` accepts a recorded loss or shutdown fault after NVIDIA has
  exited and the guards have stopped. It transfers stale requests to
  `acknowledged_loss`. A swap script must not run it automatically.

If the final flush fails, the hook retains pending requests and its device
reference, then tries to restore interception. If that also fails, inspect
`last_error`, the state and the kernel log, then retry `detach`. While
fine-grained runtime PM remains unverified, restored capture stays `quiesced`
and retains the error. `resume` retries validation. The hook reports `active`
only when capture and replay are ready. When interception is absent, new
notifications use NVIDIA's ordinary path.

If hardware fails while the hook releases its device reference, the reference
can already be gone when the failure is detected. The hook then reports
`unavailable` with an error rather than reporting a successful detach.

The hook holds a reference to its own module while it retains device context or
shutdown guards. `rmmod nvpcf_hook` therefore refuses until preparation has
succeeded and NVIDIA has exited. Module exit removes the remaining registrations
and metadata; it does not attempt notification delivery, which could fail.
Forced removal is unsupported.

## Swap ordering and recovery

1. Run `prepare` before modifying registration files, stopping services or
   revoking client handles.
2. Keep the hook's kernel-client device reference while releasing those other
   holders.
3. Run `detach`. It can still fail after the earlier changes; stop and recover
   if it does.
4. Keep the hook loaded in `guard-only` while unloading NVIDIA's dependent
   modules and then `nvidia` itself.
5. After NVIDIA exits and the guards are removed, unload the hook.
6. Load the replacement `nvidia` module. Run `load-hook.sh` to check it and load
   nvpcf_hook, then load `nvidia_modeset`, `nvidia_drm` and `nvidia_uvm` as needed.

If a swap is aborted, `resume` must check eligibility and allow initialization
before a dependent module initializes the GPU. Treat a missing control device as
an I/O error, not a successful detach. Recovery must distinguish an unloaded hook
from a loaded hook whose command failed.

`swap.sh` refuses every swap while `nvidia_drm` is loaded, because fences that
`nvidia_drm` created can outlive the module, as
[WRITEUP.md](../WRITEUP.md#fences-that-outlive-nvidia_drm) explains. Step 4
therefore does not run on a system with `nvidia_drm` loaded, and a loaded hook
is replaced by installing the new version and rebooting. With boot loading
disabled, the new version loads only when the loader runs by hand after the
reboot. With boot loading enabled, the unit loads it at boot.

## Device and power references

The kernel-client device reference uses `nvidia_dev_get_uuid` and
`nvidia_dev_put_uuid`. They use NVIDIA's normal open and close count under
`ldata_lock`, without the VFS close path's system-PM read lock or its later
PCI-removal operation. In fine-grained mode, this reference keeps callback data
allocated without keeping the GPU powered. The hook also allocates an opaque
NVIDIA stack for these API calls. Successful stack allocation can return NULL;
`stack_ready` records that allocation separately from the pointer.

NVIDIA warns if its external-kernel-client count update fails, but does not
return that failure to the hook. A successful `nvidia_dev_get_uuid` therefore
confirms the device reference, but not the count update. Run `prepare` and
`detach` before a planned reset or drain. A privileged reset or physical hardware
failure can invalidate the GPU despite the reference.

Delivery uses two separate power references:

1. The hook obtains a Linux runtime-PM reference while the GPU is active, or
   wakes it deliberately for a forced flush.
2. It calls `nvidia_dev_block_gc6` with the UUID held by its kernel-client device
   reference. This acquires NVIDIA's FINE reference and changes NVIDIA's internal
   state from `IDLE_INDICATED` to `IN_USE`. Linux's `ACTIVE` state alone does not
   make that change. The original callback can then dispatch with either the
   stock core or PR #1299's internal deferral.

NVIDIA's UVM code also acquires the device reference and blocks GC6 separately.
The hook blocks GC6 temporarily for delivery, not throughout attachment. It calls
`nvidia_dev_unblock_gc6` before releasing the Linux power reference and suppresses
replay triggers from both releases, so its own power operations do not trigger
another delivery. Ordinary replay does not call `nvidia_dev_block_gc6` while
Linux reports the GPU suspended.

If blocking GC6 fails, requests remain pending and the hook releases the Linux
reference. Every successful block gets an unblock attempt, even when dispatch
was not observed. If UUID lookup fails during unblock, the hook records the
outstanding NVIDIA FINE reference and stops replay in `quiesced`. It retains the
kernel-client device reference, stack and module reference because cleanup is
incomplete. A later explicit flush or revalidation can retry that cleanup once,
even with a pending count of zero. The device reference and pre-unbind
serialization normally keep the UUID lookup valid. If it nevertheless fails,
the hook reports the error and retains the outstanding-reference record. A
completed dispatch remains counted even if later power cleanup fails.

## Initialization and device removal

During setup, the hook obtains the required references and registers its
observer and interception functions while notification capture remains disabled.
It publishes the control device last, then enables capture. Until capture is
enabled, notifications use NVIDIA's ordinary path.

If setup or control-device creation fails, the hook normally undoes setup and
fails to load. It has not captured requests at that point, so it does not need
to flush them. If it cannot unregister a function or safely release a reference,
it remains loaded and logs the error. It tries to publish the control device if
publication has not already failed. If both publication and cleanup fail, the
hook can remain loaded without a control device.

The pre-unbind notifier runs before NVIDIA removes the device from its UUID
lookup list. It serializes with controller operations so that a concurrent
`nvidia_dev_put_uuid` finishes before list deletion. Skipping that wait during a
reference release would let NVIDIA remove the lookup entry before the release
uses it.

PCI notifications cannot prevent removal. If final delivery fails, the hook
stops capture, marks undelivered requests stale, removes the observer and releases
its kernel-client device reference. It clears saved callback arguments before
releasing the reference. Errors and stale requests keep the diagnostic state
until a person runs `acknowledge-loss` after NVIDIA exits. If interception cannot
be unregistered, or cached legacy methods make cleanup unsafe, the hook instead
retains its device reference and reports that removal may wait.

After the selected GPU is removed or a second NVIDIA GPU appears, `resume`
requests another check but keeps GPU initialization blocked. Under the device
and lifecycle locks, the worker checks the selected device, verifies that it is
the only NVIDIA GPU, and checks its fully loaded NVIDIA module and setup
requirements. It allows initialization only after those checks pass. A removed
target or unsupported GPU inventory remains `unavailable`. `waiting` means that
the target is eligible but another client must initialize it; `starting` means
that the check is in progress.

PCI notifications record a loss counter under the private lock. That counter
prevents an older successful check from clearing a newer loss. Replay readiness
also checks the loss marker. Capture can continue counting notifications while
replay is disabled.

Incomplete cleanup sets `retirement_failed` and blocks `resume` and new
attachment. This includes cases where interception functions cannot be
unregistered, a failed setup cannot be undone, or PCI removal cannot release the
NVIDIA FINE reference or kernel-client device reference. Failed old-hook
unregistration also blocks automatic attachment after system PM and a replacement
NVIDIA module that uses the old module's address. Before clearing old NVIDIA
function pointers, the hook disables redirection and waits for redirected calls
to finish. `detach` retries cleanup; `retirement_failed` stays set until cleanup
succeeds. The retry does not clear a separate delivery or shutdown fault or
acknowledge lost requests. Keeping nvpcf_hook loaded does not keep an exited
NVIDIA module's code loaded.

## System suspend and rollback

The highest-priority prepare notifier pauses replay and waits for the hook's
worker before NVIDIA takes its system-PM locks. The hook continues counting
notifications and retains its kernel-client device reference, NVIDIA stack and
NVIDIA module reference through suspend, hibernation and rollback. Its prepare
operation does not allocate memory, acquire power or release these references,
so it cannot introduce a failure that needs notifier rollback.

A post or rollback notification queues work. The worker takes
`lock_system_sleep()` before the device and lifecycle locks, so it waits until
the complete PM sequence has finished, including NVIDIA's post or rollback work.
It checks effective fine-grained runtime PM before enabling replay. If validation
fails, it retains the device reference, callback data and pending requests in
`quiesced`.

A `waiting` hook can attempt attachment. A `guard-only` hook clears its paused
flag without acquiring a device reference. Manual `prepare` and `detach` also
take the system-sleep lock and can clear that flag before the queued worker
runs. Bus removal does not clear the flag or report verified delivery while PM
remains paused.

On the test machine, NVIDIA's enabled sleep services run
`/usr/bin/nvidia-sleep.sh`. With the procfs suspend entry absent, that script
exits before changing virtual terminals or writing procfs. The hook requires
this suspend mode.

## NVIDIA's suspend count at thaw

NVIDIA's driver suspends the GPU from its PM notifier before a hibernation, and
its `freeze` callback then adds one to its suspend count. Its `restore`
callback takes that one off, and its `thaw` callback returns without doing so.
A hibernation that ends without a `restore` callback therefore leaves the count
one too high. NVIDIA's notifier then only decrements the count, leaves the GPU
suspended, and the driver refuses requests until a reboot.
[WRITEUP.md](../WRITEUP.md#waking-from-a-hybrid-sleep) has the steps and the
case of 2026-11-12, a hybrid sleep that woke from its suspend.

The hook's guard counts the calls of `nv_pmops_thaw` for the selected GPU that
no call of `nv_pmops_restore` has followed. It does not redirect either
callback, so NVIDIA's own code runs unchanged in both. At
`PM_POST_HIBERNATION`, the hook's PM notifier calls NVIDIA's `nv_pmops_restore`
once for each counted thaw. The hook's notifier has the highest priority, so
this happens before NVIDIA's notifier runs. Each call decrements NVIDIA's
count, and NVIDIA's notifier then finds the count at zero and resumes the GPU.
`PM_HIBERNATION_PREPARE` sets the hook's count to zero.

Where a `restore` callback follows the thaw, the hook does not call anything.
That is the case after a resume from the image, whose snapshot holds the state
from before the thaw, and when a hibernation in platform mode is rolled back
after the image was written, where the kernel calls `poweroff` and then
`restore`. NVIDIA's own `restore` takes the count off in both cases, and
NVIDIA's notifier resumes the GPU as it does without the hook.

The hook calls the restore callback with the device lock held, as the PM core
does, and only while NVIDIA's driver is bound to the device. The counting
belongs to the same ftrace registration as the shutdown guard. It works in
every state in which the guards are registered, including `waiting` and
`guard-only`, and it ends when the guards are unregistered. After a failed
cleanup (`retirement_failed: 1`) the guard does not count, and NVIDIA's count
stays as NVIDIA leaves it.

The correction is right only for a driver whose `freeze` adds one to the count,
whose `thaw` does nothing, whose `restore` takes one off, and whose notifier
calls `nvidia_resume` once with a priority below the hook's. The checker
compares `nvidia_suspend`, `nvidia_resume`, the six callbacks of `nv_pm_ops`,
`nv_pm_notifier`, `nv_set_system_power_state`, `nv_resume_devices` and the
notifier block `nv_pm_nb` with `tests/expected_pm_callbacks.c`, token for
token, so the loader refuses a driver whose thaw starts to undo the freeze
itself. `nv_pmops_poweroff` has the same body as `nv_pmops_thaw`, and
`nv_pmops_resume` the same as `nv_pmops_restore`. If a compiler folded such a
pair into one function, the guard would count the wrong callbacks. The ELF
check therefore requires the six callbacks at distinct addresses, and the hook
compares the resolved addresses again before it registers the guard.

`unsettled_thaws` is the hook's count of thaws that no restore has followed.
`thaw_restores` counts the restore callbacks that the hook ran, and
`thaw_failures` those that returned an error, which the hook records in
`last_error`.

## Shutdown and locking

The shutdown guard intercepts entry to `nv_shutdown_adapter`, before NVIDIA
frees interrupts or adapter resources or takes the later RM API and GPU locks.
It first calls NVIDIA's `nv_acpi_methods_uninit`, which removes both global PSR
and NVPCF handlers and waits for running handlers to finish. NVIDIA clears its
handler pointers, so later core cleanup skips the handlers already removed.
Removing only the NVPCF handler would leave the PSR callback, which also takes
the RM API lock.

Before releasing the kernel-client device reference, the hook stops capture,
redirected calls, its worker and the observer. New ACPI calls then run
synchronously through NVIDIA rather than queueing hook work with data that is
about to be freed. A temporary active Linux runtime-PM reference keeps the GPU
active during handler cleanup and resource destruction. If releasing the device
reference does not shut the GPU down, the guard obtains another temporary Linux
runtime-PM reference when a later client triggers shutdown. `guard-only` does
not retain that power reference across NVIDIA's later runtime-PM initialization.

Normal final close holds `ldata_lock`; the first stop during PCI removal can
also hold NVIDIA's Linux-device-list semaphore. NVIDIA's ordinary PSR and NVPCF
dispatch paths use the RM API and GPU locks and existing RM client handles, but
do not acquire those Linux semaphores. This lock analysis covers those paths.
Third-party kernel callbacks need separate checks.

The hook checks for legacy methods during setup and before and after a
successful initialization by another client. When it opens the device for its
kernel-client reference, it checks that result under `ldata_lock` before
incrementing usage. The retained device reference prevents ordinary
reinitialization. In `guard-only`, the hook blocks new initialization. Loading
another ACPI table does not itself populate NVIDIA's cached legacy handles. If
those handles enter an unsupported state, the hook retains its device reference
and diagnostics rather than attempting unsafe cleanup.

The hook's lock order is system-sleep serialization, device lock where needed,
lifecycle mutex, then delivery mutex. Pre-unbind already holds the device lock
and waits for the lifecycle mutex. `nv_shutdown_adapter` does not take that
mutex, including when called while the hook releases its device reference. The
private spinlock is not held while taking the device PM lock or calling RM.
Runtime-PM probes enter with the PM lock held and take only the private spinlock.

Both capture and guard handlers reserve counters before redirecting the
instruction pointer, including the gap before replacement entry. Stopping
interception waits for those reserved calls and the hook's work. Tasks-RCU grace
periods also cover the C epilogues after the counters reach zero.

The guards keep nvpcf_hook loaded until NVIDIA's exit function has finished.
The `MODULE_STATE_GOING` notification runs after exit and before NVIDIA's module
code is freed. The notifier then unregisters the guards and waits for their
redirected calls to finish. The kernel sets NVIDIA's module state to
`MODULE_STATE_GOING` before exit; the hook must wait for the later notification
before removing its guards.

## Reading NVIDIA configuration

Sysfs notes and parameters use `kernel_read`. NVIDIA's GPU `power` and
`information` files register legacy `proc_read` wrappers, so `kernel_read`
rejects them with `EINVAL` on the supported kernels. To read those two GPU files,
the hook uses exported `seq_read_iter` after checking that the file is NVIDIA's
expected `single_open` file. It requires procfs, checks `seq->file` and matches
`seq->op->show` against the checked module's power or information show function.
It does not use a generic `private_data` fallback or pass kernel memory as a
user buffer. Every path closes an opened file, including after a context
mismatch, short read or error.

NVIDIA's checked wrapper opens with `single_open`, reads under
`nv_system_pm_lock` and releases with `single_release`. Every GPU-text read by
the hook holds `lock_system_sleep` and the lifecycle mutex. Before acquiring the
device reference, it also holds the PCI device lock. Afterwards, the reference
keeps the context allocated and pre-unbind waits for the lifecycle mutex. These
conditions prevent removal of the proc entry during a read.

Because the hook requires NVIDIA's kernel suspend notifiers and an absent
procfs suspend control, the system-sleep lock prevents NVIDIA's PM writer from
changing the data during the iterator read. The hook can therefore read through
the iterator without calling the legacy read wrapper. Closing the file still
runs NVIDIA's checked `single_release` wrapper.

`tests/check_nvidia.py` compares the complete open, read and release macro tokens
with `tests/expected_procfs_wrappers.h`. It checks the show-function declarations
and requires the linked show and wrapper symbols and calls to `single_open`,
`seq_read` and `single_release`. The three kernels listed in the build commands
below export `seq_read_iter`. Ubuntu kernel commit
`102c85de1d6726aa44823e8f9740eea74216c7a5`, `fs/read_write.c:508-550` and
`fs/proc/inode.c:554-568,658-667`, defines the legacy/iterator distinction.

## Dispatch completion and replay

The original callback is `void(acpi_handle, u32, void *)`. Its data is a non-NULL
allocated `nv_acpi_t *`; that object's `notifier_data` member is NULL for NVPCF.
They are different pointers. Saved arguments are cleared before device release.

NVIDIA's callback can return before dispatch if allocation of API-lock
thread-local state fails. The hook therefore uses a kretprobe to observe
`gpuNotifySubDeviceEvent_IMPL` returning for notification index 177 in the
worker's serialized delivery task.

The checked dispatcher has two early-return assertions: one rejects lockless
ISR context, and the other rejects an invalid index. The ordinary callback
initializes thread state with `THREAD_STATE_FLAGS_NONE`, and index 177 is valid
in all four source versions listed below. Dispatch can complete even if
filtering excludes subscribers or listeners are absent. The counter records
completion of the dispatch loop; it does not confirm receipt by a subscriber.
If the probe misses the return, requests remain pending and a retry can deliver
them twice.

The hook registers the kretprobe at attachment and unregisters it before it
releases the device reference, so `detach` followed by `resume` registers it
again. It builds the `struct kretprobe` again before every registration. The
kernel leaves two things in a struct that it unregistered: the resolved address
in `kp.addr`, which `register_kretprobe` refuses beside a symbol name, and
`KPROBE_FLAG_DISABLED` in `kp.flags`. `register_kprobe` keeps that flag and
arms a probe only when it is clear, so a struct that is registered again as it
was would be registered without being armed. The hook would then see no
dispatch return, count every delivery as failed and keep the requests pending
(Ubuntu's 7.0.0-42 `kernel/kprobes.c:1707`, `1738` and `1809`; 7.0.0-38 and
6.8.0-149 have the same rules). Version 0.1.1 had this defect.

A replay trigger requires `rpm_resume` entry from `SUSPENDED`, followed by an
`rpm_return_int` event that reports `ACTIVE` under the PM lock. Idle and put
events do not enable another retry. Events caused by the hook's delivery and
reference releases are ignored. After a failed dispatch, another notification,
an external resume or an explicit control operation can retry delivery.
Delivery still obtains its own conditional Linux runtime-PM reference before
calling NVIDIA.

The hook resolves target addresses with temporary kprobes qualified by module
name, then passes the exact addresses to `ftrace_set_filter_ip`. It does not use
the exported regular-expression setter because `:mod:` requires a private
trace-array pointer. On 6.8 it adjusts the entry address using the same ENDBR
rule as that kernel's helper; on 7.0 it uses `ftrace_get_symaddr`.

## NVIDIA interfaces and compatibility checks

Attachment checks the device configuration and required symbols and
registrations. The hook uses private kernel-open functions and a symbol in
NVIDIA's precompiled core. Changes to their prototypes, dispatcher
implementation or compiled call boundaries can require a hook update even when
the symbol names remain. The source and ELF checker tests the declarations and
call boundaries described here rather than accepting a list of version numbers.

The device-reference, stack-allocation and guard declarations and their source
implementations were checked in 595.99.02, 610.57.04, 615.71.09 and 615.78.08.
The dispatcher body is identical in those tags; NVPCF is 177 and MAXCOUNT is
199, 200, 202 and 202. Stock-core ELF inspection used Ubuntu's 615.71.09
`nv-kernel.o_binary.ubuntu`. The linked 615.71.09 modules for the three kernels
listed under [Building and tests](#building-and-tests) have the required
symbols, entry instrumentation and guard calls.

The source locations below refer to NVIDIA 615.71.09 unless stated otherwise:

- `kernel-open/nvidia/nv.c:1790-1868,2215-2305,5464-5594`: GPU initialization,
  FINE references, device stop and close, and UUID reference acquisition and
  release. UUID acquisition can initialize candidate devices, which is why the
  hook must refuse to initialize one itself.
- `kernel-open/nvidia/nv-modeset-interface.c:33-44,146-177` and
  `kernel-open/common/inc/nv-linux.h:847-872`: linked callbacks that allocate and
  free the opaque NVIDIA stack, including successful allocation that returns
  NULL. Inline cache allocators are not symbols.
- `kernel-open/nvidia/nv_uvm_interface.c:142-196`: UUID device references and
  separate GC6 blocking. The hook does not copy the versioned RM-ops structure.
- `src/nvidia/src/kernel/gpu/gpu_uuid.c:43-75,325-368` and
  `src/nvidia/src/libraries/nvport/string/string_generic.c:269-339`: raw UUID
  bytes are formatted sequentially, high nibble first, in 8/4/4/4/12 hex groups.
  Kernel `uuid_parse`, not GUID byte reordering, reconstructs the raw UUID.
- `kernel-open/nvidia/nv-acpi.c:129-245,317-391` and
  `src/nvidia/arch/nvalloc/unix/src/osapi.c:4590-4653,6179-6211`: PSR and NVPCF
  callbacks, handler ownership, cached methods, cleanup and core API/GPU locks.
- `kernel-open/nvidia/nv.c:2142-2213`: `nv_shutdown_adapter` disables the adapter
  and releases resources, so global handler cleanup must happen first.
- `kernel-open/nvidia/nv.c:193-195,4630-4664,4748-4991,5112-5236`: the PM
  notifier and its block, `nvidia_suspend`, `nvidia_resume`,
  `nv_resume_devices`, `nv_set_system_power_state` and the six callbacks of
  `nv_pm_ops`, which keep NVIDIA's suspend count. They are token-identical in
  the four versions above and on the main branch of NVIDIA's repository on
  2026-11-13.
- `src/nvidia/src/kernel/rmapi/rmapi.c:682-699` and
  `src/nvidia/src/kernel/gpu/gpu_rmapi.c:624-732`: TLS allocation failure and
  dispatch completion.
- Ubuntu kernel commit `102c85de1d6726aa44823e8f9740eea74216c7a5`,
  `drivers/base/power/runtime.c:934-965`: final Linux runtime status follows the
  NVIDIA resume callback. Return events are not limited to resume completion.
- The same kernel's `drivers/base/dd.c:1338-1363` and
  `kernel/module/main.c:828-847`: pre-unbind runs before driver removal. The
  `MODULE_STATE_GOING` notification runs after exit and before module code is
  freed.
- The same kernel's `kernel/notifier.c:114-125`,
  `kernel/power/suspend.c:591-625` and `kernel/power/main.c:67-82`: robust
  notifier rollback and exported system-sleep serialization.

### Driver build ID

The hook takes a reference to a fully loaded `nvidia` module in
`MODULE_STATE_LIVE`, then reads `/sys/module/nvidia/notes/.note.gnu.build-id`
before calling private functions or registering probes. It checks the note's
header, bounds and four-byte alignment, accepts GNU ld's unpadded final
descriptor, and compares the build-ID bytes with the parameter. It does not use
the optional `struct module` build-ID field.

It repeats the comparison whenever it obtains a device reference, attaches or
revalidates, including a manual `resume` after module replacement. If the note
cannot be read, it returns the read's errno. Malformed or truncated notes return
`EBADMSG`; unsupported sizes return `E2BIG`; a missing GNU descriptor returns
`ENODATA`; and a different ID returns `ESTALE`. The kernel log reports the
expected and actual IDs.

Status reports the cached IDs and `build_id_verified`; reading it does not read
the note again or retry validation. Failed revalidation retains the device
reference and callback data, but does not report active monitoring. To use
another NVIDIA build, reload the hook with that build's checked ID. The
parameter cannot be changed through sysfs. The build ID ties the hook to the
driver build that the loader checked; the source and module checks establish
whether that build has the required interfaces.

## Status fields

- `state`: `starting`, `waiting`, `active`, `quiesced`, `suspended`, `guard-only`,
  `unavailable` or `detached`.
- `pci`, `gpu_uuid`, `nvidia_version`: the selected device and loaded version.
- `expected_nvidia_build_id`, `actual_nvidia_build_id`, `build_id_verified`:
  the required ID, latest successfully parsed note and validation state for the
  current attachment attempt.
- `device_reference`: the NVIDIA kernel-client device reference.
- `stack_ready`: successful NVIDIA stack allocation, which can return NULL.
- `nvidia_reference`: the NVIDIA module reference.
- `power_reference`: the Linux runtime-PM reference.
- `guards_registered`, `initialization_blocked`, `replay_paused`: whether guards
  are registered, GPU initialization is blocked and replay is paused.
- `retirement_failed`: incomplete cleanup that blocks attachment until `detach`
  successfully retries it. This can mean failed unregistration or retained
  resources after initialization rollback.
- `nvidia_power_reference`, `nvidia_power_release_error`: the temporary NVIDIA
  FINE reference and any failed release that still needs cleanup.
- `received_requests`: captured CHANGE calls. Ordinary calls after interception
  stops are not counted.
- `pending_requests`: captured requests not covered by observed dispatch or
  explicit loss acknowledgement.
- `deferred_requests`: captured calls while the GPU was inactive or replay was
  paused or disabled.
- `requests_dispatched`, `dispatch_batches`, `coalesced_requests`: requests
  covered by observed dispatch, completed batches, and the difference between
  the two counts.
- `dispatch_attempts`, `dispatch_failures`: attempts that reached the original
  callback, and attempts without an observed dispatcher return.
- `power_failures`, `delivery_failures`: power or device errors, and their sum
  with dispatch failures. Failing to get a conditional Linux reference because
  the GPU is inactive is ordinary deferral.
- `observer_missed`: kretprobe misses, including unrelated calls that could not
  obtain an instance before filtering.
- `redirected`, `starting_calls`, `opening_calls`, `shutdown_calls`: reserved
  replacement calls that have not yet released their counters.
- `prelock_cleanup_calls`: calls that remove NVIDIA's ACPI handlers before the
  shutdown locks.
- `guard_failures`: shutdown-guard errors.
- `unsettled_thaws`: thaw callbacks of the selected GPU in the current
  hibernation that no restore callback has followed.
- `thaw_restores`, `thaw_failures`: restore callbacks that the hook ran for
  such thaws at the end of a hibernation, and those that returned an error.
- `legacy_namespace_blocked`: cached legacy methods that prevent safe cleanup.
- `stale_pending`: pending requests became undeliverable after device loss.
- `acknowledged_loss`: requests explicitly accepted as lost.
- `last_error`: the latest errno.

## Building and tests

From the repository root:

```
make -C hook check
make -C hook modules KDIR=/usr/src/linux-headers-6.8.0-149-generic
make -C hook modules KDIR=/usr/src/linux-headers-7.0.0-42-generic
make -C hook modules KDIR=/usr/src/linux-headers-7.0.0-43-generic
python3 -I -B hook/tests/check_nvidia.py --source-tar /path/to/NVIDIA-tag.tar.gz
python3 -I -B hook/tests/check_nvidia.py --kernel-source /usr/src/nvidia-615.71.09
python3 -I -B hook/tests/check_nvidia.py --core-object /usr/src/nvidia-615.71.09/nvidia/nv-kernel.o_binary.ubuntu
python3 -I -B hook/tests/check_nvidia.py --module-object /path/to/decompressed/nvidia.ko
```

`check` compiles the hook's shared state and reference-management code and its
lifecycle functions into userspace tests. The control-client tests use ordinary
temporary files. The suite also passes AddressSanitizer and
UndefinedBehaviorSanitizer. Coverage includes:

- Request snapshots, arrivals during dispatch, absent or missed dispatch,
  duplicate retries, PM feedback and loss acknowledgement. State exploration
  tries every sequence drawn from 14 operations through depth five, including
  choices that do not apply and sequences that reach the same state. It checks
  coverage of every operation and seven lifecycle phases, failed restoration
  and recovery after revalidation. A separate matrix checks 64 combinations of
  readiness and errors.
- Device references and stack allocation, including NULL and non-NULL stacks,
  failed acquisition, attachment cleanup, one-time release and UUID reference
  release before concurrent list deletion.
- Control-device publication after setup, publication and rollback failures,
  fully loaded NVIDIA module checks, startup refusal, late ordinary PSR and
  NVPCF callbacks during handler removal, and later cleanup that finds the
  handlers already removed.
- Field parsing and build-ID parsing at every supported descriptor length,
  mixed-case hex input, malformed or truncated headers and notes, name and
  descriptor alignment, duplicate GNU notes and replacement mismatches. GNU ld
  produces real notes at seven lengths, including unpadded one- and three-byte
  descriptors. Tests of the actual hook functions check the live module and its
  note before private symbol resolution, and repeat the check during
  revalidation of a retained device reference.
- Kernel file reads, including the legacy proc-read refusal, iterator reads,
  file and show-function association, short reads, errors and cleanup. Source
  and ELF checks cover the complete NVIDIA wrapper functions used for these
  reads.

The tests also compile the hook's actual activation, restoration, module-exit,
reference, guard, PM, attachment and cleanup-retry functions with mocked kernel
operations. They check failed unregistration followed by module replacement and
manual recovery, including replacement at the same address and retention of
independent faults. Tests of the bus notifier, resume request, preparation and
initialization functions check that target loss or a second GPU blocks startup,
that an eligible but uninitialized GPU remains `waiting`, and that a concurrent
loss invalidates an earlier successful check.

The drain model records when redirection is disabled, when both grace periods
finish, when reserved calls and work finish, and when NVIDIA pointers and
callback arguments are cleared. A version of the function that clears them too
early must fail the test. These tests check the order of the C operations; they
do not simulate progress of RCU in a running kernel. The same test program models
Linux `ACTIVE` and NVIDIA `IN_USE` separately. It checks preparation and detach
with stock and patched cores, deferral while the GPU is inactive, and failure
and recovery of the temporary NVIDIA FINE reference. PM tests retain the device
reference through suspend and notifier rollback, and check restoration after a
failed detach.

The same program registers the observer through a model of the kernel's
kretprobe rules: a struct with both an address and a symbol name is refused,
registration keeps `KPROBE_FLAG_DISABLED` and arms the probe only without it,
and unregistration sets the flag and leaves the address. The mocked NVIDIA
dispatcher reaches the hook only through an armed probe, which runs the hook's
own entry and return handlers. One case runs `detach` and `resume` three times
and requires an observed delivery after each. A version of the hook that
clears only `kp.addr` before a later registration, as 0.1.1 did, must fail the
test.

It also models NVIDIA's suspend count as `nvidia_suspend` and `nvidia_resume`
keep it. The cases call NVIDIA's callbacks through the hook's guard handler as
the PM core would, and run the hook's PM notifier before NVIDIA's. The hook
takes the leftover off the count, and the GPU resumes, after a hybrid sleep
that wakes from its suspend, after a hibernation that ends with the thaw, and
after two snapshots in one hibernation. After a resume from the image, a
rollback in platform mode, an earlier failure that ends with the restore
callback, and a plain suspend, the hook does not call anything, and NVIDIA's
notifier does the resume. Without the guard, the model leaves the GPU
suspended after the hybrid sleep's wake, as the driver did on 2026-11-12, and
a later suspend does not repair that. Further cases cover an uninitialized
GPU, a freeze that fails, another device, a call from the hook's own module, a
failed restore callback, a device without NVIDIA's driver, and modules whose
thaw and poweroff or restore and resume callbacks share an address. A hook
that does not run NVIDIA's restore must fail the test.

The source checker reads archives without extracting or executing their code.
It compares the dispatcher's complete C token sequence with
`tests/expected_dispatcher.c`, and the token sequences of NVIDIA's PM
callbacks, PM notifier and suspend count functions with
`tests/expected_pm_callbacks.c`.
Backslash-newline splicing runs before removal of comments and tokenization.
Comments and whitespace are ignored; an unrecognized code change requires
source review. ELF checks require calls to exact symbol entries, either
directly or through PC32/PLT32 relocations on the call displacement with addend
-4. They reject similarly named functions and offsets that could skip
instrumentation. They also require the six callbacks of `nv_pm_ops` at distinct
addresses, with entry instrumentation at `nv_pmops_thaw` and
`nv_pmops_restore`. The tests assemble accepted and rejected ELF inputs and
change source conditions, including an assertion that rejects index 177, a
thaw that undoes the freeze itself, a notifier block with a priority, and a
thaw folded into the poweroff callback.

The module compiles against the three header targets above. Compiler-name
notices and missing pahole or vmlinux do not prevent module linking; BTF
generation is skipped without vmlinux. `dkms.conf` describes how DKMS builds the
package. These commands do not install DKMS configuration or load modules.

## Tests on the GPU

The userspace tests run shared logic and mocked kernel operations. They do not
load the hook or exercise ACPI, runtime PM or NVIDIA on a GPU. Two defects
reached a running kernel because a mock assumed more than the kernel does:
0.1 passed `misc_open`'s `private_data` to `single_open`, and 0.1.1 registered
its kretprobe again with the flags that the kernel had left in it. The
control-open test and the observer model now follow the kernel's source for
those calls, and the model of NVIDIA's suspend count follows NVIDIA's. The
other mocked kernel calls return fixed results.

The control-open test compiles the production `control_open` body with the
non-NULL miscdevice pointer that `misc_open` supplies. It checks that the unused
pointer is cleared before `single_open`, both allocation-failure paths leave
`private_data` NULL without leaks, and a successful open releases its seq-file
allocations exactly once. Removing the clear must fail the regression. The test
also keeps DKMS and module version metadata consistent. Kernel references are
`drivers/char/misc.c:153-163` and `fs/seq_file.c:58-89,573-590` at Ubuntu commit
`102c85de1d6726aa44823e8f9740eea74216c7a5`.

These tests have run on the Legion, all with the patched driver core
(615.71.09 with PR #1299) and with boot loading disabled:

- 0.1 on kernel 7.0.0-38, loaded on 2026-11-03: the hook attached and reported
  `active`. Every open of the control device logged a kernel warning, which
  0.1.1 fixed. The laptop suspended to RAM three times in the following five
  days, and the hook attached again after each resume.
- 0.1.1 on kernel 7.0.0-42, loaded on 2026-11-09:
  - Install with `--no-enable` and load: `active`, expected and loaded build
    IDs equal, and the control device opens without a warning.
  - A 60-second `trace.sh` with the GPU suspended: nine firmware notifications
    6.97 seconds apart, each handled in 5 to 15 microseconds. The GPU stayed
    suspended, and the hook held all nine.
  - A wake with `tests/check_egl.c`: the GPU was active 2.5 seconds after the
    program started and suspended again after 33 seconds. The hook delivered
    the 22 requests it held or received in that time in five batches, with
    `dispatch_failures` and `observer_missed` at 0.
  - `detach` left the hook `guard-only` without its device reference, and
    `resume` brought it back to `active`. Every delivery after that `resume`
    counted as failed, because the kretprobe was registered without being
    armed. 0.1.2 fixes that.
  - The laptop suspended to RAM twice, and the hook attached again after each
    resume.
  - UPower started a hybrid sleep at 2% battery, and the kernel wrote the
    hibernation image with the hook loaded. The later resume from that image
    failed in the boot kernel, where the hook is not loaded, for the reason in
    [WRITEUP.md](../WRITEUP.md#resume-from-hibernation).
- 0.1.2 on kernel 7.0.0-42, loaded on 2026-11-10:
  - Install with `--no-enable` and load: `active`, and
    `/sys/kernel/debug/kprobes/list` shows the probe on
    `gpuNotifySubDeviceEvent_IMPL` without `[DISABLED]`.
  - A 60-second `trace.sh` with the GPU suspended: nine firmware notifications
    6.97 seconds apart, each handled in 5 to 11 microseconds. The GPU stayed
    suspended, and the hook held all nine.
  - A wake with `tests/check_egl.c`: the GPU was active after 2.0 seconds and
    suspended again after 22.7 seconds, and the hook had then delivered all 27
    requests it had received.
  - `detach`, which removed the probe from the kprobe list, and `resume`,
    after which the list showed it again without `[DISABLED]`. The next three
    notifications were delivered and observed while the GPU was still awake,
    and four more batches after a second wake.
  - A second `detach` and `resume` and a third wake, with the same result. At
    the end the hook had received 64 requests and delivered 64 in 36 batches,
    with `dispatch_failures` and `observer_missed` at 0, and the kernel log
    held only the hook's three `attached` lines.
  - `tests/check_hook_live.py`, run by hand: a 60-second trace in balanced
    with eight notifications, each held in 5 to 8 microseconds while the GPU
    stayed suspended, and a wake with `tests/check_egl.c`, after which the GPU
    suspended again 40.9 seconds after it became active. The wake delivered
    the 12 requests that the hook held, every error count stayed at 0, and all
    12 criteria passed.
  - A hybrid sleep on 2026-11-12, which UPower started at 4% battery: the
    kernel wrote the image and suspended to RAM with the hook loaded, and the
    hook attached again when the laptop woke 40 minutes later. Since that wake
    NVIDIA's driver treats the GPU as suspended, for the reason in
    [WRITEUP.md](../WRITEUP.md#waking-from-a-hybrid-sleep), which does not
    involve the hook. A day later the hook reported `active`, with 172
    requests received and delivered and every error count at 0.

Since 2026-11-15 the hook has run with Ubuntu's unpatched driver core, loaded
at boot by `nvpcf-hook.service`:

- 0.1.2 on kernels 7.0.0-43 and 7.0.0-44:
  - `tests/check_hook_live.py --at-next-boot` ran on 2026-11-15 at 06:00, after
    the first boot on 7.0.0-43, and all 15 criteria passed. Ubuntu's core was
    loaded, the loaded nvidia module was the installed one, and
    `nvpcf-hook.service` had run the loader successfully. In 60 seconds of
    balanced the firmware raised eight notifications, each held in 4 to 19
    microseconds while the GPU stayed suspended. A wake with
    `tests/check_egl.c` delivered the 11 held requests, the GPU suspended again
    40.9 seconds after it became active, every error count stayed at 0, and
    the probe was armed after the wake.
  - Up to 2026-11-29 the laptop suspended to RAM 18 times, and the hook
    attached again after each resume.
  - Three hybrid sleeps woke from their suspend, on 2026-11-21 and twice on
    2026-11-23. Each wake logged NVIDIA's two warnings from
    [WRITEUP.md](../WRITEUP.md#waking-from-a-hybrid-sleep), and the hook
    attached again.
  - The shutdown of 2026-11-23 at 21:32 ran with the hook attached, and the
    boot two minutes later loaded it again.
  - The resume from hibernation of 2026-11-27 failed in the boot kernel, where
    the hook is not loaded, for the reason in
    [WRITEUP.md](../WRITEUP.md#resume-from-hibernation).

Version 0.1.3 runs on the Legion since the boot of 2026-11-30 at 07:23 with
kernel 7.0.0-44: `nvpcf-hook.service` checked the loaded 615.71.09 build with
the new PM callback checks, and the hook attached, with state `active` and
`guards_registered` 1. `tests/check_hook_live.py`, run by hand at 07:47,
passed 11 of its 12 criteria. In balanced the firmware raised query 0x48
every 7 seconds, each call of NVIDIA's handler returned within 20.5
microseconds, the hook counted one request per notification and held them
while the GPU slept, and the wake with `tests/check_egl.c` delivered the held
requests, with every error count at 0 and the probe armed afterwards. The
criterion that failed requires the GPU to stay suspended through a trace: in
all three traces it woke at times unrelated to the notifications, because a
test suite started a new Xvfb for each test, and each start woke the GPU
([WRITEUP.md](../WRITEUP.md#other-wakes-of-the-gpu)). These tests have not
run: the correction
of NVIDIA's suspend count in a hybrid sleep that wakes from its suspend, a
plain system suspend with 0.1.3, a resume from hibernation, and recovery after
a failed swap, which cannot run while `swap.sh` refuses every swap.
`tests/check_hook_live.py --at-next-boot` runs the check once after the next
boot. That run also checks that the unpatched core is loaded and that
`nvpcf-hook.service` ran, and it reports how the previous boot ended.

At a reboot or poweroff, NVIDIA's `nv_pci_shutdown` calls
`nv_pci_remove_helper(pci_dev, false)`, which returns before it shuts the
adapter down while the GPU's usage count is not zero
(`kernel-open/nvidia/nv-pci.c:2799-2804` and `2965-2990` in 615.71.09). The
hook's device reference is part of that count, so with the hook attached a
reboot skips NVIDIA's adapter shutdown. This is read from the source and has
not been observed.
