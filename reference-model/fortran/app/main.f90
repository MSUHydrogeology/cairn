! SPDX-License-Identifier: MIT
! Copyright (c) 2026 Anthony Kendall and the Cairn contributors
! Promises:
! - The run command writes the SPEC.md CSV tables and refuses a nonfinite final time before creating its output
!   directory.
! - The plot command writes the SVG with positive-time head profiles.
! - The benchmark command prints the checked wall times of each workload.
! Usage: groundwater run|plot case.json destination | groundwater benchmark benchmark.json REVISION [HARDWARE]
program groundwater_main
  use case_json
  use groundwater
  use groundwater_output
  use benchmark
  implicit none
  character(1024) :: command, source, destination, revision, hardware
  character(:), allocatable :: message
  type(cj_case) :: model
  type(solution_t) :: sol
  type(bench_row) :: rows(4)
  integer :: status, count, i
  call get_command_argument(1, command)
  call get_command_argument(2, source)
  call get_command_argument(3, destination)
  if (trim(command) == 'benchmark' .and. command_argument_count() >= 3) then
    revision = destination
    hardware = 'hardware not given'
    if (command_argument_count() > 3) call get_command_argument(4, hardware)
    call run_benchmark(trim(source), rows, count, message)
    if (count < 0) call stop_with(message)
    do i = 1, count
      print '(A,A,F0.6,A,F0.6,A,F0.6,A,I0,A,A,A,A)', trim(rows(i)%id), ' median ', rows(i)%median, ' min ', rows(i)%min, &
        ' max ', rows(i)%max, ' seconds (', rows(i)%repetitions, ' runs); revision ', trim(revision), '; ', trim(hardware)
    end do
    stop
  end if
  if (command_argument_count() /= 3 .or. (trim(command) /= 'run' .and. trim(command) /= 'plot')) then
    write(0, '(A)') 'usage: groundwater run|plot case.json destination | groundwater benchmark benchmark.json REVISION [HARDWARE]'
    error stop 2
  end if
  if (.not. load_case_file(trim(source), '', 0, model, message)) call stop_with(message)
  call solve(model, sol, status, message)
  if (status /= GW_OK) call stop_with(message)
  if (trim(command) == 'run') then
    call write_tables(model, sol, trim(destination), status, message)
  else
    call write_svg(model, sol, trim(destination), status, message)
  end if
  if (status /= GW_OK) call stop_with(message)
contains
  subroutine stop_with(text)
    character(*), intent(in) :: text
    write(0, '(A)') 'groundwater: ' // text
    error stop 1
  end subroutine
end program
