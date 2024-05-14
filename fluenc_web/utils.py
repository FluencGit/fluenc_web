from hostorg.models import Sales

from org.models import Institution, MainAdm, DeptAdm


def get_inst_by_role(user):
    # fixed roles ********
    # super_admin
    # finance
    # content_admin
    # ops
    # sales
    # sales_external
    # main_admin
    # dept_admin
    # student

    limit_inst = False
    limit_dept = False

    inst_ids = []
    dept_ids = []
    grps = user.groups.all()

    grp_names = [g.name for g in grps]

    if "sales" in grp_names:
        limit_inst = True
        sales_p = Sales.objects.get(internal_emp__user=user)

        inst_ids.extend(
            Institution.objects.filter(sales=sales_p).values_list("id", flat=True)
        )
    if "sales_external" in grp_names:
        limit_inst = True
        sales_p = Sales.objects.get(external_user=user)

        inst_ids.extend(
            Institution.objects.filter(sales=sales_p).values_list("id", flat=True)
        )

    if "main_admin" in grp_names:
        limit_inst = True
        main_adm = MainAdm.objects.get(user=user)
        inst_ids.append(main_adm.institution_id)

    if "dept_admin" in grp_names:
        limit_dept = True
        limit_inst = True
        dept_adm = DeptAdm.objects.select_related("dept").get(user=user)
        inst_ids.append(dept_adm.dept.institution_id)
        dept_ids.append(dept_adm.dept_id)

    return inst_ids, dept_ids, limit_inst, limit_dept
