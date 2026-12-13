! SPDX-License-Identifier: MIT
! Copyright (c) 2026 Anthony Kendall and the Cairn contributors
! Guards:
! - src/groundwater_output.f90::execute
! - src/groundwater_output.f90::write_tables
! - src/groundwater_output.f90::open_text
! - src/groundwater_output.f90::write_svg
! - src/groundwater_output.f90::escape
! - src/groundwater_output.f90::exact_head
! - src/groundwater_output.f90::join
! - src/groundwater_output.f90::shown
! - src/groundwater_output.f90::text
! - src/groundwater_output.f90::quoted
! - src/groundwater.f90::solve
! - src/groundwater.f90::positive
! - src/groundwater.f90::within_balance
! - case-reader/case_json.f90::load_case_file
! - cases/demo.json
! Whole-file guard reasons:
! cases/demo.json — document
program test_public
  use case_json
  use groundwater
  use groundwater_output
  use cairn_test
  use setup_groundwater
  implicit none
  real(dp), parameter :: pi = acos(-1.0_dp)
  call cairn_plan('demo_tables')
  call cairn_plan('demo_plot')
  call cairn_plan('invalid_cases')
  call cairn_start(__FILE__)
  call demo_tables()
  call demo_plot()
  call invalid_cases()
  call cairn_finish()
contains
  ! A new scratch folder below TMPDIR.
  function scratch() result(folder)
    character(:), allocatable :: folder
    character(1024) :: base
    integer :: length
    call get_environment_variable('TMPDIR', base, length)
    if (length == 0) base = '/tmp'
    folder = trim(base) // '/groundwater-' // itoa(int(getpid(), 8))
    call execute_command_line("mkdir -p '" // folder // "'")
  end function

  subroutine remove(folder)
    character(*), intent(in) :: folder
    call execute_command_line("rm -r '" // folder // "'")
  end subroutine

  function slurp(path) result(content)
    character(*), intent(in) :: path
    character(:), allocatable :: content
    integer :: unit, bytes
    open(newunit=unit, file=path, access='stream', form='unformatted', status='old', action='read')
    inquire(unit, size=bytes)
    allocate(character(bytes) :: content)
    read(unit) content
    close(unit)
  end function

  subroutine demo_tables()
    type(cj_case) :: model
    type(solution_t) :: sol
    character(:), allocatable :: message, folder
    character(512) :: line
    integer :: status, unit, rows, cell, column
    integer(8) :: step, read_step
    real(dp) :: time, x, head, rates(6)
    call cairn_begin('demo_tables')
    if (load_case('demo.json', model)) then
      call solve(model, sol, status, message)
      call cairn_check(status == GW_OK, 'the demo solves')
      folder = scratch()
      call write_tables(model, sol, folder, status, message)
      call cairn_check(status == GW_OK, 'the tables are written')
      open(newunit=unit, file=folder // '/heads.csv', status='old', action='read')
      read(unit, '(A)') line
      call cairn_check(trim(line) == 'step,time_day,x_m,head_m', 'the head table header')
      rows = 0
      do
        read(unit, '(A)', iostat=status) line
        if (status /= 0) exit
        read(line, *) read_step, time, x, head
        cell = int(mod(rows, int(model%cells))) + 1
        column = rows / int(model%cells) + 1
        step = model%output_steps(column)
        call cairn_check(read_step == step, 'the step column')
        call cairn_check(abs(time - real(step, dp) * model%dt_day) <= 1.0e-12_dp, 'the time column')
        call cairn_check(abs(x - sol%x_m(cell)) <= 1.0e-12_dp, 'the x column')
        call cairn_check(head == sol%heads(cell, column), 'the head column round-trips')
        rows = rows + 1
      end do
      close(unit)
      call cairn_check(rows == model%n_output * int(model%cells), 'a row for every step and cell')
      open(newunit=unit, file=folder // '/budget.csv', status='old', action='read')
      read(unit, '(A)') line
      call cairn_check(trim(line) == 'step,time_day,left_in_m2_day,right_in_m2_day,recharge_m2_day,well_out_m2_day,storage_m2_day,residual_m2_day', 'the budget table header')
      rows = 0
      do
        read(unit, '(A)', iostat=status) line
        if (status /= 0) exit
        read(line, *) read_step, time, rates
        rows = rows + 1
        call cairn_check(read_step == rows, 'the budget step column')
        call cairn_check(abs(time - real(rows, dp) * model%dt_day) <= 1.0e-12_dp, 'the budget time column')
        call cairn_check(all(rates == sol%budget(:, rows)), 'the budget rates round-trip')
      end do
      close(unit)
      call cairn_check(rows == model%steps, 'a row for every step')
      call balance(model, sol)
      call remove(folder)
    else
      call cairn_check(.false., 'the demo loads')
    end if
    call cairn_end()
  end subroutine

  ! The value of ` name="..."` in a tag; found is false when the tag has no such attribute.
  subroutine attribute(tag, name, value, found)
    character(*), intent(in) :: tag, name
    character(:), allocatable, intent(out) :: value
    logical, intent(out) :: found
    integer :: start, stop
    start = index(tag, ' ' // name // '="')
    found = start > 0
    value = ''
    if (.not. found) return
    start = start + len(name) + 3
    stop = start + index(tag(start:), '"') - 2
    value = tag(start:stop)
  end subroutine

  ! The numbers in a text of numbers separated by spaces and commas.
  function numbers(content) result(values)
    character(*), intent(in) :: content
    real(dp), allocatable :: values(:)
    integer :: i, count
    logical :: inside
    count = 0
    inside = .false.
    do i = 1, len(content)
      if (content(i:i) == ' ' .or. content(i:i) == ',') then
        inside = .false.
      else if (.not. inside) then
        inside = .true.
        count = count + 1
      end if
    end do
    allocate(values(count))
    read(content, *) values
  end function

  ! The polyline tag with the given kind and step, or an empty text.
  function find_curve(svg, kind, step) result(tag)
    character(*), intent(in) :: svg, kind
    integer(8), intent(in) :: step
    character(:), allocatable :: tag, value
    integer :: at, start
    logical :: found
    tag = ''
    start = 1
    do
      at = index(svg(start:), '<polyline')
      if (at == 0) return
      at = start + at - 1
      tag = svg(at:at + index(svg(at:), '>') - 1)
      call attribute(tag, 'data-kind', value, found)
      if (found .and. value == kind) then
        call attribute(tag, 'data-step', value, found)
        if (found .and. value == itoa(step)) return
      end if
      start = at + 1
    end do
  end function

  subroutine demo_plot()
    type(cj_case) :: model
    type(solution_t) :: sol
    character(:), allocatable :: message, folder, svg, modeled, exact, a, b
    real(dp), allocatable :: xs(:), expected(:), points(:), terms_x(:)
    real(dp) :: terms(16), time, x0, y0, x1, y1
    integer(8) :: steps(3)
    real(dp) :: times(3)
    integer :: status, tags, at, k, i, m, n
    logical :: found, found_dash
    character(len=*), parameter :: kinds(2) = ['Model', 'Exact']
    character(len=5), parameter :: shown_times(3) = ['0.025', '0.05 ', '0.1  ']
    call cairn_begin('demo_plot')
    if (load_case('demo.json', model)) then
      call solve(model, sol, status, message)
      folder = scratch()
      call write_svg(model, sol, folder // '/heads.svg', status, message)
      call cairn_check(status == GW_OK, 'the plot is written')
      svg = slurp(folder // '/heads.svg')
      call cairn_check(index(svg, '>Distance (m)</text>') > 0 .and. index(svg, '>Head (m)</text>') > 0 .and. index(svg, '>Time (days)</text>') > 0, 'the axis and legend titles')
      do k = 1, 2
        do i = 1, 3
          call cairn_check(index(svg, '>' // kinds(k) // ', ' // trim(shown_times(i)) // ' days</text>') > 0, 'a legend entry for every curve')
        end do
      end do
      tags = 0
      at = 1
      do
        n = index(svg(at:), '<polyline')
        if (n == 0) exit
        tags = tags + 1
        at = at + n
      end do
      call cairn_check(tags == 6, 'six curves')
      steps = [32_8, 64_8, 128_8]
      times = [0.025_dp, 0.05_dp, 0.1_dp]
      do k = 1, 3
        modeled = find_curve(svg, 'model', steps(k))
        exact = find_curve(svg, 'exact', steps(k))
        call cairn_check(len(modeled) > 0 .and. len(exact) > 0, 'a model and an exact curve for each time')
        if (len(modeled) == 0 .or. len(exact) == 0) cycle
        time = times(k)
        call attribute(modeled, 'stroke', a, found)
        call attribute(exact, 'stroke', b, found)
        call cairn_check(a == b, 'the pair share a color')
        call attribute(exact, 'stroke-dasharray', a, found)
        call attribute(modeled, 'stroke-dasharray', b, found_dash)
        call cairn_check(found .and. .not. found_dash, 'the exact curve is dashed')
        call attribute(exact, 'data-time-day', a, found)
        call cairn_check(found, 'the exact curve names its time')
        call attribute(exact, 'data-x-m', a, found)
        xs = numbers(a)
        terms_x = [0.0_dp, sol%x_m, 1.0_dp]
        call cairn_check(size(xs) == size(terms_x), 'the exact curve spans the domain')
        if (size(xs) /= size(terms_x)) cycle
        call cairn_check(all(xs == terms_x), 'the exact curve samples the centers and ends')
        call attribute(modeled, 'data-head-m', a, found)
        call cairn_check(all(numbers(a) == sol%heads(:, head_index(sol, steps(k)))), 'the model curve holds the solved heads')
        allocate(expected(size(xs)))
        do i = 1, size(xs)
          do m = 1, 16
            terms(m) = sin(m * pi * xs(i)) * exp(-time * (m * pi)**2) / m
          end do
          expected(i) = 1.0_dp - xs(i) - 2.0_dp / pi * sum(terms)
        end do
        call attribute(exact, 'data-head-m', a, found)
        call cairn_check(closeto(numbers(a), expected, 1.0e-9_dp), 'the exact heads match the finite-interval series')
        call attribute(exact, 'points', a, found)
        points = numbers(a)
        call cairn_check(size(points) == 2 * size(xs), 'a point for every sample')
        if (size(points) == 2 * size(xs)) then
          x0 = points(1); y1 = points(2); x1 = points(size(points) - 1); y0 = points(size(points))
          call cairn_check(x0 < x1 .and. y1 < y0, 'the axes are oriented')
          do i = 1, size(xs)
            call cairn_check(abs((points(2 * i - 1) - x0) / (x1 - x0) - xs(i)) <= 1.0e-9_dp, 'the x scale is linear')
            call cairn_check(abs((points(2 * i) - y0) / (y1 - y0) - expected(i)) <= 1.0e-9_dp, 'the y scale is linear')
          end do
        end if
        deallocate(expected)
      end do
      call remove(folder)
    else
      call cairn_check(.false., 'the demo loads')
    end if
    call cairn_end()
  end subroutine

  subroutine refused(model, what)
    type(cj_case), intent(in) :: model
    character(*), intent(in) :: what
    type(solution_t) :: sol
    integer :: status
    character(:), allocatable :: message
    call solve(model, sol, status, message)
    call cairn_check(status == GW_CASE, what)
  end subroutine

  ! The public run command refuses the overflow case before it creates its output directory.
  subroutine overflow_run()
    character(:), allocatable :: folder, message
    integer :: status, unit
    logical :: made
    folder = scratch()
    open(newunit=unit, file=folder // '/overflow.json', status='replace', action='write')
    write(unit, '(A)') '{"id":"demo","length_m":1,"cells":32,"thickness_m":0.5,"storativity":0.125,"interface_m":0.5,' // &
      '"k_left_m_day":0.25,"k_right_m_day":0.25,"initial_head_m":0,"left":{"kind":"head","value":0},' // &
      '"right":{"kind":"head","value":0},"recharge_m_day":0,"well":{"x_m":0,"extraction_m2_day":0},' // &
      '"dt_day":1e308,"steps":2,"output_steps":[0,2]}'
    close(unit)
    message = ''
    call execute('run', folder // '/overflow.json', folder // '/outputs', status, message)
    call cairn_check(status /= GW_OK, 'the run command refuses the overflow case')
    call cairn_check(index(message, 'final time') > 0, 'the refusal names the final time')
    inquire(file=folder // '/outputs', exist=made)
    call cairn_check(.not. made, 'no output directory was created')
    call remove(folder)
  end subroutine

  ! The case reader refuses the demo case with a required field missing or a number given as text.
  subroutine reader_refusals()
    character(*), parameter :: keys(2) = ['dt_day', 'steps ']
    character(:), allocatable :: folder, demo, broken, message
    type(cj_case) :: model
    integer :: k, at, start, stop, unit
    folder = scratch()
    demo = slurp(case_path('demo.json'))
    do k = 1, 2
      at = index(demo, '"' // trim(keys(k)) // '":')
      start = at + len_trim(keys(k)) + 4
      stop = start + index(demo(start:), ',') - 1
      if (k == 1) then
        broken = demo(:index(demo(:at), new_line('a'), back=.true.)) // demo(at + index(demo(at:), new_line('a')):)
      else
        broken = demo(:start - 1) // '"' // demo(start:stop - 1) // '"' // demo(stop:)
      end if
      open(newunit=unit, file=folder // '/broken.json', access='stream', form='unformatted', status='replace', &
        action='write')
      write(unit) broken
      close(unit)
      call cairn_check(.not. load_case_file(folder // '/broken.json', '', 0, model, message) .and. &
        index(message, trim(keys(k))) > 0, 'the case reader refuses a broken demo case')
    end do
    call remove(folder)
  end subroutine

  subroutine invalid_cases()
    type(cj_case) :: demo, model
    real(dp) :: nan
    call cairn_begin('invalid_cases')
    if (load_case('demo.json', demo)) then
      model = demo
      model%interface_m = 0.51_dp
      call refused(model, 'an interface off a face')
      model = demo
      model%n_output = 3
      model%output_steps(2) = 64
      model%output_steps(3) = 64
      call refused(model, 'a repeated output step')
      model = demo
      nan = 0.0_dp
      nan = nan / nan
      model%storativity = nan
      call refused(model, 'a nonfinite storativity')
      model = demo
      model%dt_day = 1.0e308_dp
      model%steps = 2
      model%n_output = 2
      model%output_steps(2) = 2
      model%left_value = 0.0_dp
      call refused(model, 'an overflowing final time')
      call overflow_run()
      call reader_refusals()
    else
      call cairn_check(.false., 'the demo loads')
    end if
    call cairn_end()
  end subroutine
end program
