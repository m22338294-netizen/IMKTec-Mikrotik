# Demo export - healthy_after_fix
/interface
add name=ether1
add name=bridge-lan
/ip dhcp-server
add name=dhcp-lan interface=bridge-lan address-pool=pool-lan
/ip firewall nat
add chain=srcnat action=masquerade out-interface-list=WAN

