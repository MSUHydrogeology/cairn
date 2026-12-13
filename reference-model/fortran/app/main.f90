! SPDX-License-Identifier: MIT
! Copyright (c) 2026 Anthony Kendall and the Cairn contributors
! Promises:
! - The run command writes the SPEC.md CSV tables and refuses a nonfinite final time before creating its output
!   directory.
! - The plot command writes the SVG with positive-time head profiles.
! - The benchmark command prints the SPEC.md benchmark report as JSON.
! Usage: groundwater run|plot case.json destination | groundwater benchmark benchmark.json REVISION [HARDWARE]
program groundwater_main
  use case_json
  use groundwater
  use groundwater_output
  use benchmark
  implicit none
  character(1024) :: command, source, destination, revision, hardware
  character(:), allocatable :: message, report
  integer :: status
  call get_command_argument(1, command)
  call get_command_argument(2, source)
  call get_command_argument(3, destination)
  if (trim(command) == 'benchmark' .and. command_argument_count() >= 3) then
    revision = destination
    hardware = ''
    if (command_argument_count() > 3) call get_command_argument(4, hardware)
    if (.not. benchmark_report(trim(source), trim(revision), trim(hardware), report, message)) call stop_with(message)
    write(*, '(A)') report
    stop
  end if
  if (command_argument_count() /= 3 .or. (trim(command) /= 'run' .and. trim(command) /= 'plot')) then
    write(0, '(A)') 'usage: groundwater run|plot case.json destination | groundwater benchmark benchmark.json REVISION [HARDWARE]'
    error stop 2
  end if
  call execute(trim(command), trim(source), trim(destination), status, message)
  if (status /= GW_OK) call stop_with(message)
contains
  subroutine stop_with(text)
    character(*), intent(in) :: text
    write(0, '(A)') 'groundwater: ' // text
    error stop 1
  end subroutine
end program
