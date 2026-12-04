"""在本地开发库升级 World Depot，并核验获批的只读 ACL。"""

module = env['ir.module.module'].search([('name', '=', 'worlddepot')], limit=1)
if not module or module.state != 'installed':
    raise RuntimeError('worlddepot 未安装，停止 ACL 升级')

print('PRE_UPGRADE', module.name, module.state, module.latest_version)
result = module.button_immediate_upgrade()
print('UPGRADE_RESULT', result)
env.cr.commit()

module = env['ir.module.module'].search([('name', '=', 'worlddepot')], limit=1)
print('POST_UPGRADE', module.name, module.state, module.latest_version)

acl = env.ref('worlddepot.access_world_depot_outbound_order_pack_product_stock_manager', raise_if_not_found=False)
if not acl:
    raise RuntimeError('升级后没有找到预期 ACL 外部 ID')
print('ACL', acl.name, acl.group_id.display_name, acl.perm_read, acl.perm_write, acl.perm_create, acl.perm_unlink)

user = env['res.users'].browse(2)
model = env['world.depot.outbound.order.pack.product'].with_user(user)
rights = {mode: model.check_access_rights(mode, raise_exception=False) for mode in ('read', 'write', 'create', 'unlink')}
print('UID2_EFFECTIVE_RIGHTS', rights)
if rights != {'read': True, 'write': False, 'create': False, 'unlink': False}:
    raise RuntimeError(f'Administrator 的有效权限与批准范围不符：{rights}')

print('RESULT PASS')
