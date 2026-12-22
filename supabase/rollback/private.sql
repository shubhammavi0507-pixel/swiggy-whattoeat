drop table wte.order_lines,wte.orders,wte.cart_lines,wte.carts,wte.proposal_shares,wte.proposals,
 wte.group_members,wte.groups,wte.decision_matches,wte.decisions,wte.memory_overrides,
 wte.web_sessions,wte.demo_sessions,wte.analyst_grants,wte.users;
drop function wte.current_student();
revoke usage on schema wte from wte_student;
drop role wte_student;
