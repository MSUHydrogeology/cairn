! SPDX-License-Identifier: MIT
! Copyright (c) 2026 Anthony Kendall and the Cairn contributors
! Guards:
! - src/groundwater.f90::solve
! - src/groundwater.f90::positive
! - src/groundwater.f90::within_balance
! - src/groundwater.f90::fsum
! - cases/verification/series.json
! - cases/verification/recharge.json
! - cases/verification/mixed-pump.json
! - cases/verification/mirrored-pump.json
! Whole-file guard reasons:
! cases/verification/series.json — document
! cases/verification/recharge.json — document
! cases/verification/mixed-pump.json — document
! cases/verification/mirrored-pump.json — document
program test_steady
  use case_json
  use groundwater
  use cairn_test
  use setup_groundwater
  implicit none
  call cairn_plan('series')
  call cairn_plan('equal_zones')
  call cairn_plan('recharge')
  call cairn_plan('mixed_pump_and_mirrored_pump')
  call cairn_plan('well_face')
  call cairn_plan('closed_recharge')
  call cairn_start(__FILE__)
  call series()
  call equal_zones()
  call recharge()
  call mixed_pump_and_mirrored_pump()
  call well_face()
  call closed_recharge()
  call cairn_finish()
contains
  ! Load and solve a case; false (and a failed check) when either step fails.
  logical function solved(relative, model, sol)
    character(*), intent(in) :: relative
    type(cj_case), intent(out) :: model
    type(solution_t), intent(out) :: sol
    integer :: status
    character(:), allocatable :: message
    solved = load_case(relative, model)
    if (solved) then
      call solve(model, sol, status, message)
      solved = status == GW_OK
    end if
    call cairn_check(solved, 'the case loads and solves')
  end function

  function last_head(model, sol) result(heads)
    type(cj_case), intent(in) :: model
    type(solution_t), intent(in) :: sol
    real(dp), allocatable :: heads(:)
    heads = sol%heads(:, head_index(sol, model%steps))
  end function

  function slopes(heads, width) result(found)
    real(dp), intent(in) :: heads(:), width
    real(dp) :: found(size(heads) - 1)
    found = (heads(2:) - heads(:size(heads) - 1)) / width
  end function

  subroutine series()
    type(cj_case) :: model
    type(solution_t) :: sol
    real(dp), allocatable :: heads(:), expected(:), slope(:)
    real(dp) :: head_limit, width, rate_limit
    integer :: k
    call cairn_begin('series')
    if (solved('verification/series.json', model, sol)) then
      heads = last_head(model, sol)
      call cairn_check(all(sol%x_m == [(0.25_dp + 0.5_dp * real(k, dp), k = 0, 7)]), 'the cell centers are exact')
      expected = 4.0_dp - min(sol%x_m, 1.0_dp) - max(sol%x_m - 1.0_dp, 0.0_dp) / 3.0_dp
      head_limit = steady_limit(model, expected)
      width = model%length_m / real(model%cells, dp)
      call cairn_check(closeto(heads, expected, head_limit), 'heads match the series answer')
      slope = slopes(heads, width)
      call cairn_check(closeto(slope(1:1), [-1.0_dp], 2.0_dp * head_limit / width), 'the left slope is -1')
      call cairn_check(closeto(slope(3:), [(-1.0_dp / 3.0_dp, k = 1, 5)], 2.0_dp * head_limit / width), 'the right slope is -1/3')
      rate_limit = steady_limit(model, [1.0_dp, -1.0_dp])
      call cairn_check(closeto(sol%budget(1:2, sol%steps), [1.0_dp, -1.0_dp], rate_limit), 'the end rates are +1 and -1')
      ! The arithmetic-mean interface flux 24/23 is the known wrong answer and must fail this limit.
      call cairn_check(abs(24.0_dp / 23.0_dp - sol%budget(1, sol%steps)) > rate_limit, 'the wrong flux is distinguished')
      call balance(model, sol)
    end if
    call cairn_end()
  end subroutine

  subroutine equal_zones()
    type(cj_case) :: model
    type(solution_t) :: sol
    real(dp), allocatable :: expected(:)
    integer :: status
    character(:), allocatable :: message
    call cairn_begin('equal_zones')
    if (load_case('verification/series.json', model)) then
      model%k_right_m_day = model%k_left_m_day
      call solve(model, sol, status, message)
      call cairn_check(status == GW_OK, 'the case solves')
      if (status == GW_OK) then
        expected = 4.0_dp - sol%x_m / 2.0_dp
        call cairn_check(closeto(last_head(model, sol), expected, steady_limit(model, expected)), 'the head is a straight line')
        call cairn_check(closeto(sol%budget(1:2, sol%steps), [0.5_dp, -0.5_dp], steady_limit(model, [0.5_dp, -0.5_dp])), 'the end rates are +1/2 and -1/2')
        call balance(model, sol)
      end if
    end if
    call cairn_end()
  end subroutine

  subroutine recharge()
    type(cj_case) :: model
    type(solution_t) :: sol
    real(dp), allocatable :: continuum(:), expected(:), heads(:)
    real(dp), parameter :: offset = 0.00390625_dp
    real(dp) :: limit
    integer :: k
    call cairn_begin('recharge')
    if (solved('verification/recharge.json', model, sol)) then
      continuum = 2.0_dp + 0.25_dp * sol%x_m * (4.0_dp - sol%x_m) / (2.0_dp * 2.0_dp)
      expected = continuum + offset
      limit = steady_limit(model, expected)
      heads = last_head(model, sol)
      call cairn_check(closeto(heads, expected, limit), 'heads match the discrete parabola')
      call cairn_check(closeto(heads - continuum, [(offset, k = 1, 8)], limit), 'the discrete head sits above the continuum by the offset')
      call cairn_check(closeto(sol%budget(1:2, sol%steps), [-0.5_dp, -0.5_dp], steady_limit(model, [-0.5_dp, -0.5_dp])), 'both ends lose 1/2')
      call balance(model, sol)
    end if
    call cairn_end()
  end subroutine

  subroutine mixed_pump_and_mirrored_pump()
    type(cj_case) :: model, mirror
    type(solution_t) :: sol, mirrored
    real(dp), allocatable :: expected(:), heads(:), slope(:), normal(:), row(:)
    real(dp) :: limit
    integer(8) :: steps(2), step
    integer :: k
    call cairn_begin('mixed_pump_and_mirrored_pump')
    if (solved('verification/mixed-pump.json', model, sol) .and. solved('verification/mirrored-pump.json', mirror, mirrored)) then
      expected = 2.0_dp + 0.25_dp * (4.0_dp - sol%x_m) / 2.0_dp + (0.5_dp - 0.25_dp) * max(1.25_dp - sol%x_m, 0.0_dp) / 2.0_dp
      limit = steady_limit(model, expected)
      heads = last_head(model, sol)
      call cairn_check(closeto(heads, expected, limit), 'heads match the pumped profile')
      slope = slopes(heads, model%length_m / real(model%cells, dp))
      call cairn_check(closeto(slope(1:2), [-0.25_dp, -0.25_dp], 4.0_dp * limit), 'the slope left of the well')
      call cairn_check(closeto(slope(3:), [(-0.125_dp, k = 1, 5)], 4.0_dp * limit), 'the slope right of the well')
      call cairn_check(closeto(sol%budget(1:5, sol%steps), [0.5_dp, -0.25_dp, 0.0_dp, 0.25_dp, 0.0_dp], steady_limit(model, [0.5_dp, -0.25_dp])), 'the signed rates')
      steps = [1_8, 96_8]
      do k = 1, 2
        step = steps(k)
        normal = sol%heads(:, head_index(sol, step))
        call cairn_check(closeto(mirrored%heads(:, head_index(mirrored, step)), normal(size(normal):1:-1), steady_limit(model, normal)), 'the mirror reverses the heads')
        row = sol%budget(:, step)
        call cairn_check(closeto(mirrored%budget(:, step), [row(2), row(1), row(3), row(4), row(5), row(6)], steady_limit(model, row)), 'the mirror swaps the ends')
      end do
      call balance(model, sol)
      call balance(mirror, mirrored)
    end if
    call cairn_end()
  end subroutine

  logical function same_outputs(a, b, head_limit, rate_limit)
    type(solution_t), intent(in) :: a, b
    real(dp), intent(in) :: head_limit, rate_limit
    same_outputs = closeto(pack(a%heads, .true.), pack(b%heads, .true.), head_limit) .and. closeto(pack(a%budget, .true.), pack(b%budget, .true.), rate_limit)
  end function

  subroutine well_face()
    type(cj_case) :: model, moved, variant
    type(solution_t) :: sol, face, on_face, in_cell, left
    real(dp) :: variants(4, 2), largest
    integer :: status, v
    character(:), allocatable :: message
    call cairn_begin('well_face')
    if (solved('verification/mixed-pump.json', model, sol)) then
      moved = model
      moved%well_x_m = 1.0_dp
      call solve(moved, face, status, message)
      call cairn_check(status == GW_OK, 'the face case solves')
      call cairn_check(closeto(face%x_m, sol%x_m, 1.0e-12_dp), 'the centers agree')
      call cairn_check(same_outputs(face, sol, 1.0e-9_dp, 1.0e-8_dp), 'a well on a face matches one in the cell to its right')
      call balance(moved, face)
      ! Decimal faces can fall on opposite sides of their intended face in binary64.
      variants = reshape([1.0_dp, 0.3_dp, 0.35_dp, 0.299_dp, 0.2_dp, 0.06_dp, 0.07_dp, 0.059_dp], [4, 2])
      do v = 1, 2
        variant = model
        variant%cells = 10
        variant%length_m = variants(1, v)
        variant%interface_m = variants(1, v) / 2.0_dp
        variant%well_x_m = variants(2, v)
        call solve(variant, on_face, status, message)
        call cairn_check(status == GW_OK, 'the variant solves')
        call balance(variant, on_face)
        variant%well_x_m = variants(3, v)
        call solve(variant, in_cell, status, message)
        call cairn_check(same_outputs(in_cell, on_face, 1.0e-9_dp, 1.0e-8_dp), 'the tie rule puts the face in the right cell')
        variant%well_x_m = variants(4, v)
        call solve(variant, left, status, message)
        largest = maxval(abs(on_face%heads(:, size(on_face%heads, 2)) - left%heads(:, size(left%heads, 2))))
        call cairn_check(largest > 1.0e-9_dp, 'a well left of the face differs')
      end do
    end if
    call cairn_end()
  end subroutine

  subroutine closed_recharge()
    type(cj_case) :: model, huge_case
    type(solution_t) :: sol
    real(dp) :: expected
    integer :: status, i
    integer(8) :: k
    character(:), allocatable :: message
    call cairn_begin('closed_recharge')
    if (load_case('verification/recharge.json', model)) then
      model%left_is_head = 0
      model%right_is_head = 0
      model%left_value = 0.0_dp
      model%right_value = 0.0_dp
      model%n_output = int(model%steps) + 1
      do i = 1, model%n_output
        model%output_steps(i) = i - 1
      end do
      call solve(model, sol, status, message)
      call cairn_check(status == GW_OK, 'the closed case solves')
      if (status == GW_OK) then
        do i = 1, size(sol%output_steps)
          expected = 2.0_dp + (0.25_dp / 0.125_dp) * real(sol%output_steps(i), dp) * model%dt_day
          call cairn_check(closeto(sol%heads(:, i), [(expected, k = 1, 8)], steady_limit(model, [expected])), 'every cell holds H + Rt/S')
        end do
        do k = 1, sol%steps
          call cairn_check(closeto(sol%budget(1:5, k), [0.0_dp, 0.0_dp, 1.0_dp, 0.0_dp, 1.0_dp], steady_limit(model, [1.0_dp])), 'the closed rates')
        end do
        call balance(model, sol)
      end if
      ! At this datum the representable storage increments cannot match the source.
      huge_case = model
      huge_case%initial_head_m = 2.0_dp**55
      huge_case%storativity = 1.0_dp
      huge_case%n_output = 2
      huge_case%output_steps(2) = huge_case%steps
      call solve(huge_case, sol, status, message)
      call cairn_check(status == GW_BALANCE, 'an unrepresentable datum fails the balance')
    end if
    call cairn_end()
  end subroutine
end program
