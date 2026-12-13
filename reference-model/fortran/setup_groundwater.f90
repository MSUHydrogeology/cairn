! SPDX-License-Identifier: MIT
! Copyright (c) 2026 Anthony Kendall and the Cairn contributors
! Promises:
! - Find the shared case files in the standalone or Cairn source layout and load them.
! - closeto, steady_limit and balance give the tolerance checks the test files share.

module setup_groundwater
  use case_json
  use groundwater
  use cairn_test
  implicit none
  private
  public :: case_path, load_case, load_study_case, closeto, steady_limit, balance
contains
  ! The path of a file below the shared cases folder: `cases` beside this file, else `../cases`.
  function case_path(relative) result(path)
    character(*), intent(in) :: relative
    character(:), allocatable :: path, folder
    character(*), parameter :: here = __FILE__
    logical :: found
    folder = here(1:index(here, '/', back=.true.) - 1)
    inquire(file=folder // '/cases/demo.json', exist=found)
    if (found) then
      path = folder // '/cases/' // relative
    else
      path = folder // '/../cases/' // relative
    end if
  end function

  ! The case at a path relative to the cases folder, for example `verification/series.json`; false when it refuses.
  logical function load_case(relative, model)
    character(*), intent(in) :: relative
    type(cj_case), intent(out) :: model
    character(:), allocatable :: message
    load_case = load_case_file(case_path(relative), '', 0, model, message)
    if (.not. load_case) write(0, '(A)') message
  end function

  ! Case `index` (zero-based) of the array `key` of a study file below the cases folder.
  logical function load_study_case(relative, key, index, model)
    character(*), intent(in) :: relative, key
    integer, intent(in) :: index
    type(cj_case), intent(out) :: model
    character(:), allocatable :: message
    load_study_case = load_case_file(case_path(relative), key, index, model, message)
    if (.not. load_study_case) write(0, '(A)') message
  end function

  ! True when every pair of values differs by at most `tolerance`.
  logical function closeto(actual, expected, tolerance)
    real(dp), intent(in) :: actual(:), expected(:), tolerance
    closeto = size(actual) == size(expected)
    if (closeto) closeto = all(abs(actual - expected) <= tolerance)
  end function

  ! The steady limit of SPEC.md: 512 eps N times the larger of one and the largest reference magnitude.
  real(dp) function steady_limit(model, expected)
    type(cj_case), intent(in) :: model
    real(dp), intent(in) :: expected(:)
    steady_limit = 512.0_dp * epsilon(1.0_dp) * real(model%cells, dp) * max(1.0_dp, maxval(abs(expected)))
  end function

  ! Check each step's residual and the end-to-end storage balance of a solved case.
  subroutine balance(model, sol)
    type(cj_case), intent(in) :: model
    type(solution_t), intent(in) :: sol
    real(dp), allocatable :: net(:), scale(:)
    integer(8) :: step
    integer :: first, last
    real(dp) :: stored
    do step = 1, sol%steps
      associate (r => sol%budget(:, step))
        call cairn_check(abs(r(6) - (r(1) + r(2) + r(3) - r(4) - r(5))) <= 1.0e-12_dp, 'the residual equals net input minus storage')
        call cairn_check(abs(r(6)) / max(abs(r(1)) + abs(r(2)) + abs(r(3)) + abs(r(4)) + abs(r(5)), 1.0_dp) <= 1.0e-9_dp, 'the step balances')
      end associate
    end do
    first = head_index(sol, 0_8)
    last = head_index(sol, model%steps)
    if (first == 0 .or. last == 0) return
    net = sol%budget(1, :) + sol%budget(2, :) + sol%budget(3, :) - sol%budget(4, :)
    scale = abs(sol%budget(1, :)) + abs(sol%budget(2, :)) + abs(sol%budget(3, :)) + abs(sol%budget(4, :))
    stored = model%storativity * (model%length_m / real(model%cells, dp)) * sum(sol%heads(:, last) - sol%heads(:, first))
    call cairn_check(abs(stored - model%dt_day * sum(net)) <= 1.0e-9_dp * max(model%dt_day * sum(scale), 1.0_dp), 'the run balances')
  end subroutine
end module
